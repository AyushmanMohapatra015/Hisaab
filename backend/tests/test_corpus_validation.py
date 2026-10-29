import json

import pytest

from app.evaluation.corpus import validate_corpus
from app.gnani.mock import mock_wav


def sample(tmp_path):
    (tmp_path / "clip.wav").write_bytes(mock_wav())
    item = dict(
        id="sample",
        reference_date="2026-10-29",
        employers=[],
        variants={"clean": "clip.wav"},
        truth={"intent": "QUERY_ALL", "ops": []},
    )
    (tmp_path / "one.json").write_text(json.dumps(item), encoding="utf-8")
    return item


@pytest.mark.parametrize("fault", ["duplicate", "escape", "missing", "wav", "date", "money"])
def test_invalid_corpus_is_rejected_before_evaluation(tmp_path, fault):
    item = sample(tmp_path)
    if fault == "duplicate":
        (tmp_path / "two.json").write_text(json.dumps(item), encoding="utf-8")
    elif fault == "escape":
        item["variants"]["clean"] = "../outside.wav"
    elif fault == "missing":
        item["variants"]["clean"] = "missing.wav"
    elif fault == "wav":
        (tmp_path / "clip.wav").write_bytes(b"invalid")
    elif fault == "date":
        item["reference_date"] = "2026-13-01"
    else:
        item["truth"] = dict(
            intent="ADD_ENTRIES",
            ops=[
                dict(
                    kind="PAYMENT",
                    employer="synthetic",
                    date="2026-10-29",
                    amount_inr=True,
                )
            ],
        )
    (tmp_path / "one.json").write_text(json.dumps(item), encoding="utf-8")
    with pytest.raises(ValueError):
        validate_corpus(tmp_path)


def test_valid_corpus_returns_stable_labels(tmp_path):
    sample(tmp_path)
    assert validate_corpus(tmp_path) == [tmp_path / "one.json"]
