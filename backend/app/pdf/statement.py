"""Pure monthly statement model, integer reconciliation, HTML builder, and WeasyPrint adapter."""

from __future__ import annotations

import calendar
import html
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from string import Template
from typing import Any, Protocol
from zoneinfo import ZoneInfo

MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
SAFE_ID_CHARS_RE = re.compile(r"[^A-Za-z0-9_-]+")
HINDI_MONTH_NAMES = (
    "जनवरी",
    "फरवरी",
    "मार्च",
    "अप्रैल",
    "मई",
    "जून",
    "जुलाई",
    "अगस्त",
    "सितंबर",
    "अक्टूबर",
    "नवंबर",
    "दिसंबर",
)
KIND_LABELS_HI = {
    "WORK": "काम",
    "PAYMENT": "पैसे मिले",
    "ADVANCE": "एडवांस",
}

MAX_STATEMENT_PERIOD_ROWS = 500
MAX_STATEMENT_HTML_BYTES = 512 * 1024
MAX_STATEMENT_PDF_BYTES = 4 * 1024 * 1024

TEMPLATE_PATH = Path(__file__).resolve().parent / "templates" / "statement.html"


class StatementError(ValueError):
    """Base error for statement validation, missing ownership, limits, or rendering."""


class StatementValidationError(StatementError):
    """Raised when month or employer_id input format is invalid."""


class StatementNotFoundError(StatementError):
    """Raised when worker or worker-owned employer does not exist."""


class StatementLimitError(StatementError):
    """Raised when period row count, HTML size, or PDF size exceeds configured bounds."""


class StatementForbiddenResourceError(StatementError):
    """Raised when the PDF renderer attempts to fetch any external or local URL."""


class StatementRenderUnavailableError(RuntimeError):
    """Raised when WeasyPrint or native Pango/HarfBuzz/font libraries are unavailable."""


class StatementRenderer(Protocol):
    def render_pdf(self, html_content: str) -> bytes: ...


@dataclass(frozen=True)
class MonthBounds:
    month: str
    year: int
    month_num: int
    period_start: str
    period_end: str
    next_month_start: str
    period_label_hi: str


@dataclass(frozen=True)
class StatementRow:
    entry_id: str
    seq: int
    work_date: str
    kind: str
    kind_label_hi: str
    days_half_units: int | None
    days_display: str
    rate_inr: int | None
    earned_inr: int
    received_inr: int


@dataclass(frozen=True)
class StatementData:
    worker_id: str
    worker_name: str | None
    employer_id: str
    employer_name: str
    month: str
    period_start: str
    period_end: str
    next_month_start: str
    period_label_hi: str
    generated_at_ist: str
    opening_balance_inr: int
    period_days_half_units: int
    period_days_display: str
    period_earned_inr: int
    period_received_inr: int
    closing_balance_inr: int
    rows: tuple[StatementRow, ...]
    chain_head: str
    integrity_code: str


def validate_employer_id_input(employer_id: object) -> str:
    if type(employer_id) is not str:
        raise StatementValidationError("invalid_employer_id")
    cleaned = employer_id.strip()
    if not cleaned or len(cleaned) > 128 or any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise StatementValidationError("invalid_employer_id")
    return cleaned


def parse_statement_month(month: object) -> MonthBounds:
    if type(month) is not str or not month.isascii():
        raise StatementValidationError("invalid_statement_month")
    match = MONTH_RE.fullmatch(month)
    if not match:
        raise StatementValidationError("invalid_statement_month")
    year = int(match.group(1))
    month_num = int(match.group(2))
    if not 1970 <= year <= 2100:
        raise StatementValidationError("invalid_statement_month")
    last_day = calendar.monthrange(year, month_num)[1]
    start_date = date(year, month_num, 1)
    end_date = date(year, month_num, last_day)
    if month_num == 12:
        next_start = date(year + 1, 1, 1)
    else:
        next_start = date(year, month_num + 1, 1)
    label_hi = f"{HINDI_MONTH_NAMES[month_num - 1]} {year}"
    return MonthBounds(
        month=month,
        year=year,
        month_num=month_num,
        period_start=start_date.isoformat(),
        period_end=end_date.isoformat(),
        next_month_start=next_start.isoformat(),
        period_label_hi=label_hi,
    )


def _to_half_day_units(days: object) -> int:
    if type(days) not in {int, float}:
        raise StatementValidationError("invalid_entry_days")
    try:
        dec = Decimal(str(days))
    except Exception as exc:
        raise StatementValidationError("invalid_entry_days") from exc
    if not dec.is_finite() or dec <= 0:
        raise StatementValidationError("invalid_entry_days")
    half_units = dec * 2
    if half_units != half_units.to_integral_value():
        raise StatementValidationError("invalid_entry_days")
    return int(half_units)


def format_half_day_units(half_units: int) -> str:
    if type(half_units) is not int or half_units < 0:
        raise StatementValidationError("invalid_half_day_units")
    whole, rem = divmod(half_units, 2)
    return f"{whole}.5" if rem else str(whole)


def format_inr(amount: int) -> str:
    if type(amount) is not int:
        raise StatementValidationError("invalid_integer_rupees")
    if amount < 0:
        return f"-₹{abs(amount)}"
    return f"₹{amount}"


def safe_statement_filename(employer_id: str, month: str) -> str:
    bounds = parse_statement_month(month)
    emp_clean = SAFE_ID_CHARS_RE.sub("", employer_id)[:8] or "emp"
    return f"hisaab-statement-{bounds.month}-{emp_clean}.pdf"


def _normalize_generated_at(generated_at: datetime | str) -> tuple[str, str]:
    ist = ZoneInfo("Asia/Kolkata")
    if isinstance(generated_at, datetime):
        dt = generated_at.astimezone(ist) if generated_at.tzinfo else generated_at.replace(tzinfo=ist)
    elif isinstance(generated_at, str):
        parsed = datetime.fromisoformat(generated_at)
        dt = parsed.astimezone(ist) if parsed.tzinfo else parsed.replace(tzinfo=ist)
    else:
        raise StatementValidationError("invalid_generated_at")
    iso_str = dt.isoformat()
    human_str = dt.strftime("%Y-%m-%d %H:%M:%S IST")
    return iso_str, human_str


def build_statement_data(
    *,
    worker_id: str,
    worker_name: str | None,
    employer_id: str,
    employer_name: str,
    month: str,
    active_entries: Sequence[Mapping[str, Any]],
    chain_head: str,
    generated_at: datetime | str,
    max_rows: int = MAX_STATEMENT_PERIOD_ROWS,
) -> StatementData:
    if type(worker_id) is not str or not worker_id.strip():
        raise StatementValidationError("invalid_worker_id")
    emp_id = validate_employer_id_input(employer_id)
    if type(employer_name) is not str or not employer_name.strip():
        raise StatementValidationError("invalid_employer_name")
    bounds = parse_statement_month(month)
    if (
        type(chain_head) is not str
        or len(chain_head) < 8
        or any(ch not in "0123456789abcdefABCDEF" for ch in chain_head[:8])
    ):
        raise StatementValidationError("invalid_chain_head")
    gen_iso, _ = _normalize_generated_at(generated_at)

    opening_balance = 0
    period_candidates: list[tuple[str, int, str, Mapping[str, Any]]] = []

    for idx, entry in enumerate(active_entries):
        if entry.get("employer_id") != emp_id:
            continue
        kind = entry.get("kind")
        if kind == "VOID":
            continue
        if kind not in KIND_LABELS_HI:
            raise StatementValidationError("invalid_entry_kind")
        work_date = entry.get("work_date")
        if type(work_date) is not str:
            raise StatementValidationError("invalid_entry_work_date")
        try:
            parsed_date = date.fromisoformat(work_date)
        except ValueError as exc:
            raise StatementValidationError("invalid_entry_work_date") from exc
        if parsed_date.isoformat() != work_date:
            raise StatementValidationError("invalid_entry_work_date")

        amount_inr = entry.get("amount_inr")
        if type(amount_inr) is not int or amount_inr <= 0:
            raise StatementValidationError("invalid_entry_amount")

        if work_date < bounds.period_start:
            if kind == "WORK":
                opening_balance += amount_inr
            else:
                opening_balance -= amount_inr
        elif bounds.period_start <= work_date < bounds.next_month_start:
            seq_val = entry.get("seq")
            seq_int = seq_val if type(seq_val) is int else idx
            entry_id = str(entry.get("id") or f"row_{idx}")
            period_candidates.append((work_date, seq_int, entry_id, entry))

    if len(period_candidates) > max_rows:
        raise StatementLimitError("statement_row_limit_exceeded")

    period_candidates.sort(key=lambda item: (item[0], item[1], item[2]))

    statement_rows: list[StatementRow] = []
    period_days_half_units = 0
    period_earned_inr = 0
    period_received_inr = 0

    for work_date, seq_int, entry_id, entry in period_candidates:
        kind = entry["kind"]
        amount_inr = entry["amount_inr"]
        if kind == "WORK":
            half_units = _to_half_day_units(entry.get("days"))
            rate_inr = entry.get("rate_inr")
            if type(rate_inr) is not int or rate_inr <= 0:
                raise StatementValidationError("invalid_entry_rate")
            period_days_half_units += half_units
            period_earned_inr += amount_inr
            statement_rows.append(
                StatementRow(
                    entry_id=entry_id,
                    seq=seq_int,
                    work_date=work_date,
                    kind=kind,
                    kind_label_hi=KIND_LABELS_HI[kind],
                    days_half_units=half_units,
                    days_display=format_half_day_units(half_units),
                    rate_inr=rate_inr,
                    earned_inr=amount_inr,
                    received_inr=0,
                )
            )
        else:
            period_received_inr += amount_inr
            statement_rows.append(
                StatementRow(
                    entry_id=entry_id,
                    seq=seq_int,
                    work_date=work_date,
                    kind=kind,
                    kind_label_hi=KIND_LABELS_HI[kind],
                    days_half_units=None,
                    days_display="—",
                    rate_inr=None,
                    earned_inr=0,
                    received_inr=amount_inr,
                )
            )

    closing_balance_inr = opening_balance + period_earned_inr - period_received_inr
    normalized_worker_name = (
        worker_name.strip() if isinstance(worker_name, str) and worker_name.strip() else None
    )

    return StatementData(
        worker_id=worker_id,
        worker_name=normalized_worker_name,
        employer_id=emp_id,
        employer_name=employer_name.strip(),
        month=bounds.month,
        period_start=bounds.period_start,
        period_end=bounds.period_end,
        next_month_start=bounds.next_month_start,
        period_label_hi=bounds.period_label_hi,
        generated_at_ist=gen_iso,
        opening_balance_inr=opening_balance,
        period_days_half_units=period_days_half_units,
        period_days_display=format_half_day_units(period_days_half_units),
        period_earned_inr=period_earned_inr,
        period_received_inr=period_received_inr,
        closing_balance_inr=closing_balance_inr,
        rows=tuple(statement_rows),
        chain_head=chain_head.lower(),
        integrity_code=chain_head[:8].lower(),
    )


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def render_statement_html(
    statement: StatementData,
    *,
    max_html_bytes: int = MAX_STATEMENT_HTML_BYTES,
) -> str:
    _, generated_label = _normalize_generated_at(statement.generated_at_ist)
    worker_display = _esc(statement.worker_name) if statement.worker_name else "दर्ज नहीं"

    if statement.rows:
        row_Parts: list[str] = []
        for row in statement.rows:
            rate_str = _esc(format_inr(row.rate_inr)) if row.rate_inr is not None else "—"
            earned_str = _esc(format_inr(row.earned_inr)) if row.earned_inr > 0 else "—"
            received_str = _esc(format_inr(row.received_inr)) if row.received_inr > 0 else "—"
            row_Parts.append(
                "      "
                f'<tr data-entry-id="{_esc(row.entry_id)}">'
                f'<td class="date-col">{_esc(row.work_date)}</td>'
                f'<td class="kind-col">{_esc(row.kind_label_hi)}</td>'
                f'<td class="num days-col">{_esc(row.days_display)}</td>'
                f'<td class="num rate-col">{rate_str}</td>'
                f'<td class="num earned-col">{earned_str}</td>'
                f'<td class="num received-col">{received_str}</td>'
                "</tr>"
            )
        rows_html = "\n".join(row_Parts)
        entries_section = (
            '  <table class="entries-table">\n'
            "    <thead>\n"
            "      <tr>\n"
            "        <th>तारीख</th>\n"
            "        <th>विवरण</th>\n"
            '        <th class="num">काम (दिन)</th>\n'
            '        <th class="num">दिहाड़ी (दर)</th>\n'
            '        <th class="num">कमाई</th>\n'
            '        <th class="num">मिले</th>\n'
            "      </tr>\n"
            "    </thead>\n"
            "    <tbody>\n"
            f"{rows_html}\n"
            '      <tr class="totals-row">\n'
            '        <td colspan="2">इस महीने का कुल योग</td>\n'
            '        <td class="num" data-testid="table-total-days">'
            f"{_esc(statement.period_days_display)} दिन</td>\n"
            '        <td class="num">—</td>\n'
            '        <td class="num" data-testid="table-total-earned">'
            f"{_esc(format_inr(statement.period_earned_inr))}</td>\n"
            '        <td class="num" data-testid="table-total-received">'
            f"{_esc(format_inr(statement.period_received_inr))}</td>\n"
            "      </tr>\n"
            "    </tbody>\n"
            "  </table>"
        )
    else:
        entries_section = (
            '  <div class="empty-box" data-testid="empty-month-notice">'
            "इस महीने कोई काम या लेन-देन दर्ज नहीं है। शुरुआती और अंतिम बाकी ऊपर दिखाया गया है।"
            "</div>"
        )

    template = Template(TEMPLATE_PATH.read_text(encoding="utf-8"))
    rendered = template.safe_substitute(
        period_label_hi=_esc(statement.period_label_hi),
        period_start=_esc(statement.period_start),
        period_end=_esc(statement.period_end),
        generated_at_label=_esc(generated_label),
        employer_name=_esc(statement.employer_name),
        worker_name_display=worker_display,
        month=_esc(statement.month),
        integrity_code=_esc(statement.integrity_code),
        opening_balance_display=_esc(format_inr(statement.opening_balance_inr)),
        period_days_display=_esc(f"{statement.period_days_display} दिन"),
        period_earned_display=_esc(format_inr(statement.period_earned_inr)),
        period_received_display=_esc(format_inr(statement.period_received_inr)),
        closing_balance_display=_esc(format_inr(statement.closing_balance_inr)),
        entries_section_html=entries_section,
    )
    encoded = rendered.encode("utf-8")
    if len(encoded) > max_html_bytes:
        raise StatementLimitError("statement_size_limit_exceeded")
    return rendered


def strict_zero_url_fetcher(url: str, timeout: int = 10, ssl_context: Any = None) -> dict[str, Any]:
    """Block all external HTTP/HTTPS, file://, data:, and relative path fetches."""
    raise StatementForbiddenResourceError("external_resource_forbidden")


class WeasyPrintRenderer:
    """Isolated WeasyPrint adapter using local Pango/Fontconfig and blocking all URL fetches."""

    def __init__(self, *, max_pdf_bytes: int = MAX_STATEMENT_PDF_BYTES):
        self.max_pdf_bytes = max_pdf_bytes

    @staticmethod
    def is_available() -> bool:
        try:
            import weasyprint  # noqa: F401
            from weasyprint.text.fonts import FontConfiguration  # noqa: F401

            return True
        except Exception:
            return False

    def render_pdf(self, html_content: str) -> bytes:
        if type(html_content) is not str or not html_content.strip():
            raise StatementValidationError("empty_statement_html")
        if len(html_content.encode("utf-8")) > MAX_STATEMENT_HTML_BYTES:
            raise StatementLimitError("statement_size_limit_exceeded")
        try:
            import weasyprint
            from weasyprint.text.fonts import FontConfiguration
        except Exception as exc:
            raise StatementRenderUnavailableError("pdf_renderer_unavailable") from exc

        try:
            font_config = FontConfiguration()
            doc = weasyprint.HTML(
                string=html_content,
                base_url="about:blank",
                url_fetcher=strict_zero_url_fetcher,
            )
            pdf_bytes = doc.write_pdf(font_config=font_config)
        except StatementError:
            raise
        except Exception as exc:
            raise StatementRenderUnavailableError("pdf_renderer_unavailable") from exc

        if not isinstance(pdf_bytes, bytes) or not pdf_bytes.startswith(b"%PDF-") or len(pdf_bytes) < 100:
            raise StatementRenderUnavailableError("pdf_renderer_unavailable")
        if len(pdf_bytes) > self.max_pdf_bytes:
            raise StatementLimitError("statement_size_limit_exceeded")
        return pdf_bytes


def specimen_statements() -> dict[str, StatementData]:
    """Hindi specimens with conjuncts, nukta, long names and multiple pages."""
    fixed_time = "2026-10-29T12:00:00+05:30"

    # 1. Worked reconciliation + conjuncts/nukta + negative closing balance (-1)
    reconciliation_entries = [
        dict(
            id="prior-1",
            seq=1,
            employer_id="emp-specimen-1",
            kind="WORK",
            work_date="2026-09-15",
            days=1.0,
            rate_inr=300,
            amount_inr=300,
        ),
        dict(
            id="oct-work-1",
            seq=2,
            employer_id="emp-specimen-1",
            kind="WORK",
            work_date="2026-10-05",
            days=1.0,
            rate_inr=500,
            amount_inr=500,
        ),
        dict(
            id="oct-pay-1",
            seq=3,
            employer_id="emp-specimen-1",
            kind="PAYMENT",
            work_date="2026-10-12",
            days=None,
            rate_inr=None,
            amount_inr=400,
        ),
        dict(
            id="oct-adv-1",
            seq=4,
            employer_id="emp-specimen-1",
            kind="ADVANCE",
            work_date="2026-10-19",
            days=None,
            rate_inr=None,
            amount_inr=401,
        ),
    ]
    conjunct_negative = build_statement_data(
        worker_id="worker-specimen-1",
        worker_name="रमेश विश्वकर्मा (राजमिस्त्री सहायक — लकड़ी और चिनाई कार्य)",
        employer_id="emp-specimen-1",
        employer_name="श्री कृष्णमूर्ति राजेंद्र प्रसाद शर्मा ठेकेदार (निर्माण एवं मरम्मत साइट फेज़-२)",
        month="2026-10",
        active_entries=reconciliation_entries,
        chain_head="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90",
        generated_at=fixed_time,
    )

    # 2. Multi-page specimen (65 dated entries across the month)
    multipage_entries: list[dict[str, Any]] = [
        dict(
            id="mp-open",
            seq=1,
            employer_id="emp-specimen-2",
            kind="WORK",
            work_date="2026-09-28",
            days=2.0,
            rate_inr=550,
            amount_inr=1100,
        )
    ]
    for idx in range(1, 66):
        day_num = ((idx - 1) % 31) + 1
        date_str = f"2026-10-{day_num:02d}"
        if idx % 3 == 0:
            multipage_entries.append(
                dict(
                    id=f"mp-pay-{idx:03d}",
                    seq=idx + 1,
                    employer_id="emp-specimen-2",
                    kind="PAYMENT" if idx % 6 else "ADVANCE",
                    work_date=date_str,
                    days=None,
                    rate_inr=None,
                    amount_inr=350,
                )
            )
        else:
            multipage_entries.append(
                dict(
                    id=f"mp-work-{idx:03d}",
                    seq=idx + 1,
                    employer_id="emp-specimen-2",
                    kind="WORK",
                    work_date=date_str,
                    days=1.5 if idx % 2 else 0.5,
                    # Even rate keeps half-day earnings in exact whole rupees.
                    rate_inr=526,
                    amount_inr=789 if idx % 2 else 263,
                )
            )

    multipage = build_statement_data(
        worker_id="worker-specimen-2",
        worker_name="सुरेन्द्र कुमार पासवान",
        employer_id="emp-specimen-2",
        employer_name="अब्दुल ग़फ़्फ़ार ख़ान एंड ब्रदर्स कॉन्ट्रैक्टिंग कंपनी",
        month="2026-10",
        active_entries=multipage_entries,
        chain_head="89abcdef0123456789abcdef0123456789abcdef0123456789abcdef01234567",
        generated_at=fixed_time,
    )

    # 3. No-period-rows specimen with opening/closing carry-forward and empty-month notice
    empty_month = build_statement_data(
        worker_id="worker-specimen-3",
        worker_name=None,
        employer_id="emp-specimen-3",
        employer_name="द्वारकाधीश कंस्ट्रक्शन एंड फ़ाउंडेशन वर्कर्स",
        month="2026-10",
        active_entries=[
            dict(
                id="em-prior-adv",
                seq=1,
                employer_id="emp-specimen-3",
                kind="ADVANCE",
                work_date="2026-09-20",
                days=None,
                rate_inr=None,
                amount_inr=450,
            )
        ],
        chain_head="fedcba9876543210fedcba9876543210fedcba9876543210fedcba9876543210",
        generated_at=fixed_time,
    )

    return {
        "conjunct_negative": conjunct_negative,
        "multipage": multipage,
        "empty_month": empty_month,
    }
