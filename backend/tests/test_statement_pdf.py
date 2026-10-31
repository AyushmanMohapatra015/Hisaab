"""Statement arithmetic, snapshot isolation, security and API regressions."""

import asyncio
import html
import re
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, insert, select

from app import main
from app.config import Settings
from app.ledger import service
from app.ledger.hashchain import entry_hash
from app.ledger.models import employers, entries
from app.ledger.service import Ledger
from app.pdf.statement import (
    MAX_STATEMENT_HTML_BYTES,
    MAX_STATEMENT_PERIOD_ROWS,
    StatementForbiddenResourceError,
    StatementLimitError,
    StatementNotFoundError,
    StatementRenderUnavailableError,
    StatementValidationError,
    build_statement_data,
    parse_statement_month,
    render_statement_html,
    safe_statement_filename,
    specimen_statements,
    strict_zero_url_fetcher,
)

FIXED_NOW = datetime(2026, 10, 29, 12, 0, tzinfo=ZoneInfo("Asia/Kolkata"))


class FakePdfRenderer:
    """Deterministic offline renderer for route/template tests without host native libraries."""

    def __init__(self):
        self.calls: list[str] = []

    def render_pdf(self, html_content: str) -> bytes:
        if "<img" in html_content or "http://" in html_content or "https://" in html_content:
            strict_zero_url_fetcher("https://forbidden.example/asset")
        self.calls.append(html_content)
        digest = entry_hash(
            {
                "prev_hash": "0" * 64,
                "html_len": len(html_content),
                "audio_sha256": "",
            }
        )[:16]
        return f"%PDF-1.7\n%FakeHisaabStatement:{digest}\n%%EOF\n".encode("ascii")


def test_summary_endpoint_owned_month_totals_without_pdf_runtime_or_writes(tmp_path):
    cfg = Settings(_env_file=None, data_dir=tmp_path, db_url=f"sqlite:///{tmp_path / 'summary.db'}")
    app = main.create_app(cfg)
    with TestClient(app) as client:
        profile = client.post("/api/profile", json={}).json()
        worker = profile["worker_id"]
        headers = {"Authorization": f"Bearer {profile['token']}"}
        seed_raw_entries(
            app.state.ledger,
            worker,
            [("emp-1", "Sharma")],
            [
                dict(
                    id="prior",
                    employer_id="emp-1",
                    kind="WORK",
                    work_date="2026-09-30",
                    days=1.0,
                    rate_inr=300,
                    amount_inr=300,
                ),
                dict(
                    id="work",
                    employer_id="emp-1",
                    kind="WORK",
                    work_date="2026-10-01",
                    days=1.0,
                    rate_inr=500,
                    amount_inr=500,
                ),
                dict(id="pay", employer_id="emp-1", kind="PAYMENT", work_date="2026-10-02", amount_inr=801),
                dict(
                    id="future",
                    employer_id="emp-1",
                    kind="WORK",
                    work_date="2026-11-01",
                    days=1.0,
                    rate_inr=500,
                    amount_inr=500,
                ),
            ],
        )
        url = "/api/statement-summary?employer_id=emp-1&month=2026-10"
        assert client.get(url).status_code == 401
        foreign = client.post("/api/profile", json={}).json()
        assert client.get(url, headers={"Authorization": f"Bearer {foreign['token']}"}).status_code == 404
        assert client.get(url.replace("2026-10", "2026-13"), headers=headers).status_code == 400
        before = app.state.ledger.integrity(worker)
        response = client.get(url, headers=headers)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        body = response.json()
        assert body["opening_balance_inr"] == 300
        assert body["period_earned_inr"] == 500
        assert body["period_received_inr"] == 801
        assert body["closing_balance_inr"] == -1
        assert body["period_days_display"] == "1"
        assert "rows" not in body and "worker_id" not in body and "chain_head" not in body
        assert app.state.ledger.integrity(worker) == before
        batch = app.state.ledger.prepare_void(worker, "work")
        app.state.ledger.confirm(worker, batch, True)
        assert client.get(url, headers=headers).json()["closing_balance_inr"] == -501
        empty = client.get(url.replace("2026-10", "2026-12"), headers=headers).json()
        assert empty["period_earned_inr"] == empty["period_received_inr"] == 0
        assert empty["opening_balance_inr"] == empty["closing_balance_inr"] == -1


def test_statement_endpoint_ownership_headers_and_failures(tmp_path):
    cfg = Settings(_env_file=None, data_dir=tmp_path, db_url=f"sqlite:///{tmp_path / 'api.db'}")
    app = main.create_app(cfg)
    app.state.pdf_renderer = FakePdfRenderer()
    with TestClient(app) as client:
        profile = client.post("/api/profile", json={}).json()
        worker = profile["worker_id"]
        headers = {"Authorization": f"Bearer {profile['token']}"}
        seed_raw_entries(app.state.ledger, worker, [("emp-1", "शर्मा जी")], [])
        url = "/api/statement.pdf?employer_id=emp-1&month=2026-10"
        assert client.get(url).status_code == 401
        assert client.get(url + "&token=" + profile["token"]).status_code == 401
        foreign = client.post("/api/profile", json={}).json()
        assert client.get(url, headers={"Authorization": f"Bearer {foreign['token']}"}).status_code == 404
        assert client.get(url.replace("2026-10", "2026-13"), headers=headers).status_code == 400
        head = app.state.ledger.integrity(worker)["head"]
        response = client.get(url, headers=headers)
        assert response.status_code == 200
        assert response.content.startswith(b"%PDF-")
        assert response.headers["content-type"] == "application/pdf"
        assert response.headers["cache-control"] == "private, no-store"
        assert response.headers["x-content-type-options"] == "nosniff"
        assert app.state.ledger.entries(worker) == []
        assert app.state.ledger.integrity(worker)["head"] == head

        class Unavailable:
            def render_pdf(self, text):
                raise StatementRenderUnavailableError("private/native/path")

        app.state.pdf_renderer = Unavailable()
        response = client.get(url, headers=headers)
        assert response.status_code == 503
        assert response.json()["detail"] == "pdf_renderer_unavailable"
        assert "private/native" not in response.text


async def test_cancelled_render_keeps_slot_until_thread_exits_and_allows_purge(tmp_path):
    import httpx

    started, release = threading.Event(), threading.Event()

    class Blocking:
        def render_pdf(self, text):
            started.set()
            release.wait(5)
            return b"%PDF-1.7\n%%EOF"

    app = main.create_app(
        Settings(_env_file=None, data_dir=tmp_path, db_url=f"sqlite:///{tmp_path / 'race.db'}")
    )
    async with app.router.lifespan_context(app):
        app.state.pdf_renderer = Blocking()
        worker, token = app.state.ledger.create_profile()
        seed_raw_entries(app.state.ledger, worker, [("emp-1", "शर्मा जी")], [])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            headers = {"Authorization": f"Bearer {token}"}
            url = "/api/statement.pdf?employer_id=emp-1&month=2026-10"
            task = asyncio.create_task(client.get(url, headers=headers))
            try:
                assert await asyncio.to_thread(started.wait, 3)
                task.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await task
                assert (await client.get(url, headers=headers)).json()["detail"] == "pdf_renderer_busy"
                assert (await client.delete("/api/me", headers=headers)).status_code == 204
                assert len(app.state.locks) == 0
                assert (await client.get(url, headers=headers)).status_code == 401
            finally:
                release.set()
                for _ in range(100):
                    if not app.state.pdf_slots.locked():
                        break
                    await asyncio.sleep(0.01)
                assert not app.state.pdf_slots.locked()


@pytest.fixture(autouse=True)
def frozen_clock(monkeypatch):
    monkeypatch.setattr(service, "now", lambda: FIXED_NOW)
    monkeypatch.setattr(main, "now", lambda: FIXED_NOW)


def seed_raw_entries(
    ledger: Ledger,
    worker_id: str,
    employer_list: list[tuple[str, str]],
    entry_specs: list[dict],
) -> None:
    """Insert arbitrary historical dates directly with valid hash-chain links for multi-month testing."""
    with ledger.transaction() as conn:
        for emp_id, emp_name in employer_list:
            exists = conn.scalar(
                select(employers.c.id).where(employers.c.id == emp_id, employers.c.worker_id == worker_id)
            )
            if not exists:
                conn.execute(
                    insert(employers).values(
                        id=emp_id,
                        worker_id=worker_id,
                        name=emp_name,
                        name_norm=emp_name,
                        created_at="2026-01-01T00:00:00+05:30",
                    )
                )
        head = (
            conn.scalar(
                select(entries.c.entry_hash)
                .where(entries.c.worker_id == worker_id)
                .order_by(entries.c.seq.desc())
                .limit(1)
            )
            or "0" * 64
        )
        for idx, spec in enumerate(entry_specs):
            row = dict(
                id=spec.get("id", f"e-{idx}-{service.uid()[:8]}"),
                worker_id=worker_id,
                employer_id=spec["employer_id"],
                utterance_id=None,
                kind=spec["kind"],
                work_date=spec["work_date"],
                days=spec.get("days"),
                rate_inr=spec.get("rate_inr"),
                amount_inr=spec.get("amount_inr", 0),
                voids_entry_id=spec.get("voids_entry_id"),
                audio_sha256="",
                prev_hash=head,
                created_at=spec.get("created_at", "2026-10-29T10:00:00+05:30"),
            )
            row["entry_hash"] = entry_hash(row)
            conn.execute(insert(entries).values(**row))
            head = row["entry_hash"]


def extract_testid_value(rendered_html: str, testid: str) -> str:
    pattern = rf'data-testid="{re.escape(testid)}"[^>]*>([^<]+)<'
    match = re.search(pattern, rendered_html)
    assert match is not None, f"Missing data-testid={testid}"
    return html.unescape(match.group(1)).strip()


# ==============================================================================
# 1. Independent Arithmetic & Reconciliation Expectations
# ==============================================================================


def test_worked_reconciliation_fixture_opening_300_earned_500_received_801_next_month_and_later_void(
    tmp_path,
):
    """
    Worked reconciliation fixture required by brief:
    - Opening = 300 (before 2026-10-01)
    - Period earnings = 500, period receipts = 801 -> Closing MUST be -1
    - A next-month earning of 1,000 (2026-11-01) MUST NOT change October closing (-1)
    - If the period's 500 earning is later voided, regeneration of 2026-10 MUST show closing -501
      using the same original receipts (801).
    Asserted independently in both DTO and rendered HTML table without calling production calculator.
    """
    ledger = Ledger(f"sqlite:///{tmp_path / 'reconcile.db'}")
    worker, _ = ledger.create_profile("रमेश")
    seed_raw_entries(
        ledger,
        worker,
        [("emp-sharma", "शर्मा जी")],
        [
            # Prior month: +500 work - 200 payment = +300 opening
            dict(
                id="sep-work",
                employer_id="emp-sharma",
                kind="WORK",
                work_date="2026-09-30",
                days=1.0,
                rate_inr=500,
                amount_inr=500,
            ),
            dict(
                id="sep-pay",
                employer_id="emp-sharma",
                kind="PAYMENT",
                work_date="2026-09-30",
                amount_inr=200,
            ),
            # Target month (2026-10): +500 work, -400 payment, -401 advance = -301 net
            dict(
                id="oct-work-500",
                employer_id="emp-sharma",
                kind="WORK",
                work_date="2026-10-10",
                days=1.0,
                rate_inr=500,
                amount_inr=500,
            ),
            dict(
                id="oct-pay-400",
                employer_id="emp-sharma",
                kind="PAYMENT",
                work_date="2026-10-15",
                amount_inr=400,
            ),
            dict(
                id="oct-adv-401",
                employer_id="emp-sharma",
                kind="ADVANCE",
                work_date="2026-10-20",
                amount_inr=401,
            ),
            # Next month (2026-11): +1,000 work ( makes all-time balance +999, must not affect Oct!)
            dict(
                id="nov-work-1000",
                employer_id="emp-sharma",
                kind="WORK",
                work_date="2026-11-01",
                days=2.0,
                rate_inr=500,
                amount_inr=1000,
            ),
        ],
    )

    # All-time current balance is 300 + 500 - 801 + 1000 = 999
    assert ledger.employers(worker)[0]["balance_inr"] == 999

    snap1 = ledger.statement_snapshot(worker, "emp-sharma", "2026-10")
    assert snap1.opening_balance_inr == 300
    assert snap1.period_earned_inr == 500
    assert snap1.period_received_inr == 801
    assert snap1.closing_balance_inr == -1
    assert snap1.period_days_half_units == 2
    assert snap1.period_days_display == "1"
    assert [r.entry_id for r in snap1.rows] == ["oct-work-500", "oct-pay-400", "oct-adv-401"]

    html1 = render_statement_html(snap1)
    assert extract_testid_value(html1, "opening-balance") == "₹300"
    assert extract_testid_value(html1, "period-earned") == "₹500"
    assert extract_testid_value(html1, "period-received") == "₹801"
    assert extract_testid_value(html1, "closing-balance") == "-₹1"
    assert extract_testid_value(html1, "table-total-earned") == "₹500"
    assert extract_testid_value(html1, "table-total-received") == "₹801"

    # Now void the October 500 earning via the ledger void path
    void_batch = ledger.prepare_void(worker, "oct-work-500")
    ledger.confirm(worker, void_batch, True)

    snap2 = ledger.statement_snapshot(worker, "emp-sharma", "2026-10")
    assert snap2.opening_balance_inr == 300
    assert snap2.period_earned_inr == 0
    assert snap2.period_received_inr == 801
    assert snap2.closing_balance_inr == -501
    assert snap2.period_days_half_units == 0
    assert snap2.period_days_display == "0"
    assert [r.entry_id for r in snap2.rows] == ["oct-pay-400", "oct-adv-401"]
    assert snap2.integrity_code != snap1.integrity_code

    html2 = render_statement_html(snap2)
    assert extract_testid_value(html2, "opening-balance") == "₹300"
    assert extract_testid_value(html2, "period-earned") == "₹0"
    assert extract_testid_value(html2, "period-received") == "₹801"
    assert extract_testid_value(html2, "closing-balance") == "-₹501"


def test_half_day_rounding_negative_opening_empty_month_and_leap_year_boundaries(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'boundaries.db'}")
    worker, _ = ledger.create_profile(None)
    # 0.5 day @ 501 = 251 (persisted rounded integer in entries.amount_inr)
    # 1.5 days @ 333 = 500 (int((3 * 333 + 1) // 2) = 500)
    seed_raw_entries(
        ledger,
        worker,
        [("emp-1", "वर्मा जी")],
        [
            # Dec 2023 advance of 1000 -> Jan 2024 opening is -1000
            dict(
                id="dec23-adv",
                employer_id="emp-1",
                kind="ADVANCE",
                work_date="2023-12-31",
                amount_inr=1000,
            ),
            # Jan 2024: 0.5 day @ 501 -> 251 on Jan 1; 1.5 days @ 333 -> 500 on Jan 31
            dict(
                id="jan24-w1",
                employer_id="emp-1",
                kind="WORK",
                work_date="2024-01-01",
                days=0.5,
                rate_inr=501,
                amount_inr=251,
            ),
            dict(
                id="jan24-w2",
                employer_id="emp-1",
                kind="WORK",
                work_date="2024-01-31",
                days=1.5,
                rate_inr=333,
                amount_inr=500,
            ),
            # Leap Feb 29, 2024: 1.0 day @ 400 -> 400
            dict(
                id="feb24-leap",
                employer_id="emp-1",
                kind="WORK",
                work_date="2024-02-29",
                days=1.0,
                rate_inr=400,
                amount_inr=400,
            ),
            # March 1, 2024 payment of 151
            dict(
                id="mar24-pay",
                employer_id="emp-1",
                kind="PAYMENT",
                work_date="2024-03-01",
                amount_inr=151,
            ),
        ],
    )

    # 1. Dec 2023: opening 0, earned 0, received 1000, closing -1000
    dec23 = ledger.statement_snapshot(worker, "emp-1", "2023-12")
    assert (
        dec23.opening_balance_inr == 0
        and dec23.period_earned_inr == 0
        and dec23.period_received_inr == 1000
        and dec23.closing_balance_inr == -1000
    )

    # 2. Jan 2024 (year rollover): opening -1000, earned 251 + 500 = 751, received 0, closing -249, days = 2
    jan24 = ledger.statement_snapshot(worker, "emp-1", "2024-01")
    assert jan24.opening_balance_inr == -1000
    assert jan24.period_earned_inr == 751
    assert jan24.period_received_inr == 0
    assert jan24.closing_balance_inr == -249
    assert jan24.period_days_display == "2"

    # 3. Leap Feb 2024: includes 2024-02-29, excludes 2024-03-01; opening -249 + 400 = +151
    feb24 = ledger.statement_snapshot(worker, "emp-1", "2024-02")
    assert feb24.period_start == "2024-02-01"
    assert feb24.period_end == "2024-02-29"
    assert feb24.next_month_start == "2024-03-01"
    assert feb24.opening_balance_inr == -249
    assert feb24.period_earned_inr == 400
    assert feb24.period_received_inr == 0
    assert feb24.closing_balance_inr == 151

    # 4. Empty month (April 2024): opening = 151 - 151 = 0, zero rows, closing = 0
    apr24 = ledger.statement_snapshot(worker, "emp-1", "2024-04")
    assert apr24.opening_balance_inr == 0
    assert apr24.period_earned_inr == 0
    assert apr24.period_received_inr == 0
    assert apr24.closing_balance_inr == 0
    assert apr24.rows == ()
    apr_html = render_statement_html(apr24)
    assert 'data-testid="empty-month-notice"' in apr_html
    assert "दर्ज नहीं" in apr_html  # optional worker_name is None


# ==============================================================================
# 2. Employer/Worker Isolation, Same-Date Ordering & Consistent Worker Chain Head
# ==============================================================================


def test_employer_and_worker_isolation_same_date_ordering_and_per_worker_chain_head(tmp_path):
    ledger = Ledger(f"sqlite:///{tmp_path / 'isolation.db'}")
    worker_a, _ = ledger.create_profile("अमित")
    worker_b, _ = ledger.create_profile("बिरजू")

    seed_raw_entries(
        ledger,
        worker_a,
        [("emp-a1", "शर्मा जी"), ("emp-a2", "गुप्ता जी")],
        [
            dict(
                id="a1-row1",
                employer_id="emp-a1",
                kind="WORK",
                work_date="2026-10-05",
                days=1.0,
                rate_inr=600,
                amount_inr=600,
            ),
            dict(
                id="a1-row2",
                employer_id="emp-a1",
                kind="PAYMENT",
                work_date="2026-10-05",
                amount_inr=250,
            ),
            dict(
                id="a1-row3",
                employer_id="emp-a1",
                kind="ADVANCE",
                work_date="2026-10-05",
                amount_inr=50,
            ),
            # Second employer on worker A (advances worker A's chain head, must NOT affect emp-a1 totals)
            dict(
                id="a2-row1",
                employer_id="emp-a2",
                kind="WORK",
                work_date="2026-10-06",
                days=1.0,
                rate_inr=900,
                amount_inr=900,
            ),
        ],
    )
    seed_raw_entries(
        ledger,
        worker_b,
        [("emp-b1", "तिवारी जी")],
        [
            dict(
                id="b1-row1",
                employer_id="emp-b1",
                kind="WORK",
                work_date="2026-10-05",
                days=1.0,
                rate_inr=700,
                amount_inr=700,
            )
        ],
    )

    expected_head_a = ledger.integrity(worker_a)["head"]
    snap_a1 = ledger.statement_snapshot(worker_a, "emp-a1", "2026-10")

    # emp-a2's 900 earning does not leak into emp-a1
    assert snap_a1.period_earned_inr == 600
    assert snap_a1.period_received_inr == 300
    assert snap_a1.closing_balance_inr == 300
    # Same-date (2026-10-05) entries preserve deterministic insertion (seq) order
    assert [r.entry_id for r in snap_a1.rows] == ["a1-row1", "a1-row2", "a1-row3"]
    # Chain head is the per-worker chain head (includes a2-row1), NOT an employer-only chain
    assert snap_a1.chain_head == expected_head_a
    assert snap_a1.integrity_code == expected_head_a[:8]

    # Cross-owner employer ID lookup fails closed with StatementNotFoundError("employer_not_found")
    with pytest.raises(StatementNotFoundError, match="employer_not_found"):
        ledger.statement_snapshot(worker_a, "emp-b1", "2026-10")
    with pytest.raises(StatementNotFoundError, match="employer_not_found"):
        ledger.statement_snapshot(worker_a, "non-existent-id", "2026-10")


@pytest.mark.parametrize(
    "bad_month",
    [
        "",
        "2026",
        "2026-00",
        "2026-13",
        "2026-2",
        "2026-02-01",
        "२०२६-१०",
        "2026/10",
        "../2026-10",
        "2026-10; DROP TABLE entries;",
        "1969-12",
        "2101-01",
    ],
)
def test_invalid_month_strings_rejected(bad_month):
    with pytest.raises(StatementValidationError, match="invalid_statement_month"):
        parse_statement_month(bad_month)


# ==============================================================================
# 3. Deterministic Snapshot Consistency Under Concurrent Ledger Commit
# ==============================================================================


def test_single_transaction_snapshot_consistency_under_concurrent_ledger_commit(tmp_path):
    """
    Prove that statement_snapshot reads entries and chain_head from a single consistent SQLite
    read transaction even when a second Ledger instance commits a new entry mid-snapshot,
    using deterministic threading.Event synchronization rather than time.sleep.
    """
    db_url = f"sqlite:///{tmp_path / 'concurrent_snapshot.db'}"
    ledger1 = Ledger(db_url)
    ledger2 = Ledger(db_url)
    worker, _ = ledger1.create_profile("रमेश")
    seed_raw_entries(
        ledger1,
        worker,
        [("emp-1", "शर्मा जी")],
        [
            dict(
                id="initial-work",
                employer_id="emp-1",
                kind="WORK",
                work_date="2026-10-29",
                days=1.0,
                rate_inr=500,
                amount_inr=500,
            )
        ],
    )
    initial_head = ledger1.integrity(worker)["head"]

    # Prepare a second batch on ledger2 ready to commit
    batch2 = ledger2.prepare(
        worker,
        [dict(kind="PAYMENT", employer="शर्मा जी", date="2026-10-29", amount_inr=200)],
    )

    worker_query_seen = threading.Event()
    writer_committed = threading.Event()
    hook_active = True

    @event.listens_for(ledger1.engine, "after_cursor_execute")
    def pause_inside_snapshot_tx(conn, cursor, statement, parameters, context, executemany):
        nonlocal hook_active
        if hook_active and "FROM workers" in statement:
            hook_active = False
            worker_query_seen.set()
            assert writer_committed.wait(timeout=5.0), "Writer thread did not commit in time"

    snapshot_result: list = []
    snapshot_error: list = []

    def run_reader():
        try:
            snapshot_result.append(ledger1.statement_snapshot(worker, "emp-1", "2026-10"))
        except Exception as exc:
            snapshot_error.append(exc)

    reader_thread = threading.Thread(target=run_reader)
    reader_thread.start()

    # Wait until reader has opened its BEGIN transaction and queried workers
    assert worker_query_seen.wait(timeout=5.0)

    # Commit the payment on ledger2 while reader's transaction is mid-flight
    ledger2.confirm(worker, batch2, True)
    new_head = ledger2.integrity(worker)["head"]
    assert new_head != initial_head
    writer_committed.set()

    reader_thread.join(timeout=5.0)
    assert not snapshot_error, f"Snapshot raised error: {snapshot_error}"
    snap = snapshot_result[0]

    # Reader's WAL snapshot was anchored at BEGIN before writer committed:
    # both rows AND chain_head reflect the exact pre-commit state, never a torn mix!
    assert snap.period_earned_inr == 500
    assert snap.period_received_inr == 0
    assert snap.closing_balance_inr == 500
    assert snap.chain_head == initial_head
    assert snap.integrity_code == initial_head[:8]

    # A subsequent snapshot sees the committed payment and the new chain_head together
    snap_after = ledger1.statement_snapshot(worker, "emp-1", "2026-10")
    assert snap_after.period_received_inr == 200
    assert snap_after.closing_balance_inr == 300
    assert snap_after.chain_head == new_head
    assert snap_after.integrity_code == new_head[:8]

    ledger1.engine.dispose()
    ledger2.engine.dispose()


# ==============================================================================
# 4. HTML Escaping, Zero-URL Fetcher, Safe Filename & Resource Bounds
# ==============================================================================


def test_html_escaping_forbidden_url_fetches_safe_filename_and_bounds():
    malicious_worker = '<script>alert("xss")</script><img src="http://evil.invalid/x">'
    malicious_employer = 'शर्मा & Sons <iframe src="file:///etc/passwd">"ठेकेदार"</iframe>'
    stmt = build_statement_data(
        worker_id="w-1",
        worker_name=malicious_worker,
        employer_id='emp/../evil"id\r\n',
        employer_name=malicious_employer,
        month="2026-10",
        active_entries=[],
        chain_head="abcdef0123456789" * 4,
        generated_at=FIXED_NOW,
    )
    rendered = render_statement_html(stmt)
    assert "<script>" not in rendered
    assert "<iframe" not in rendered
    assert '<img src="http://evil.invalid/x">' not in rendered
    assert "&lt;script&gt;" in rendered
    assert "&lt;iframe" in rendered

    # Safe ASCII disposition filename strips path traversal, quotes, and CRLF
    fname = safe_statement_filename('emp/../evil"id\r\n', "2026-10")
    assert fname == "hisaab-statement-2026-10-empevili.pdf"
    assert "/" not in fname and "\\" not in fname and '"' not in fname and "\r" not in fname

    # Zero-URL fetcher blocks all external, local file, and relative URLs
    for forbidden_url in [
        "http://example.com/font.ttf",
        "https://cdn.example.com/style.css",
        "file:///etc/passwd",
        "file:///C:/Windows/win.ini",
        "data:image/png;base64,AAAA",
        "../secrets.txt",
    ]:
        with pytest.raises(StatementForbiddenResourceError, match="external_resource_forbidden"):
            strict_zero_url_fetcher(forbidden_url)

    # Row limit: 501 rows raises StatementLimitError without silent truncation
    many_entries = [
        dict(
            id=f"r-{i}",
            seq=i,
            employer_id="emp-1",
            kind="WORK",
            work_date="2026-10-01",
            days=1.0,
            rate_inr=500,
            amount_inr=500,
        )
        for i in range(MAX_STATEMENT_PERIOD_ROWS + 1)
    ]
    with pytest.raises(StatementLimitError, match="statement_row_limit_exceeded"):
        build_statement_data(
            worker_id="w-1",
            worker_name="रमेश",
            employer_id="emp-1",
            employer_name="शर्मा जी",
            month="2026-10",
            active_entries=many_entries,
            chain_head="0" * 64,
            generated_at=FIXED_NOW,
        )

    # HTML byte limit
    with pytest.raises(StatementLimitError, match="statement_size_limit_exceeded"):
        render_statement_html(stmt, max_html_bytes=128)

    # Specimen fixtures (conjuncts/nukta/negative balance and multi-page) build and render cleanly
    specimens = specimen_statements()
    assert specimens["conjunct_negative"].closing_balance_inr == -1
    assert len(specimens["multipage"].rows) == 65
    for spec in specimens.values():
        spec_html = render_statement_html(spec)
        assert "हिसाब की पर्ची" in spec_html
        assert len(spec_html.encode("utf-8")) <= MAX_STATEMENT_HTML_BYTES


def test_statement_specimen_work_rows_have_exact_whole_rupee_earnings():
    for specimen in specimen_statements().values():
        for row in specimen.rows:
            if row.kind == "WORK":
                assert row.days_half_units * row.rate_inr == row.earned_inr * 2
    multipage = specimen_statements()["multipage"]
    assert multipage.closing_balance_inr == 16894


# ==============================================================================
# 5. API Delivery, Headers, Read-Only Guarantee, Renderer Failure & Purge Race
# ==============================================================================
