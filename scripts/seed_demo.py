"""Create a separate synthetic demo profile; never seeds real profiles."""

import json

from app.config import Settings
from app.ledger.service import Ledger, now


def main():
    cfg = Settings()
    ledger = Ledger(cfg.db_url)
    worker, token = ledger.create_profile("नमूना मजदूर")
    for name, days, rate, paid in [
        ("शर्मा जी", 3, 500, 600),
        ("वर्मा जी", 2, 600, 400),
        ("खान साहब", 1.5, 700, 300),
    ]:
        batch = ledger.prepare(
            worker,
            [
                dict(
                    kind="WORK",
                    employer=name,
                    date=now().date().isoformat(),
                    days=days,
                    rate_inr=rate,
                ),
                dict(
                    kind="PAYMENT",
                    employer=name,
                    date=now().date().isoformat(),
                    amount_inr=paid,
                ),
            ],
            "synthetic-seed",
        )
        ledger.confirm(worker, batch, True)
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.data_dir / "demo-profile.json"
    path.write_text(
        json.dumps(dict(worker_id=worker, token=token, synthetic=True)),
        encoding="utf-8",
    )
    print(f"Created separate synthetic demo profile. Private credentials saved in {path} (Git ignored).")
    print(ledger.integrity(worker)["status"])
    ledger.engine.dispose()


if __name__ == "__main__":
    main()
