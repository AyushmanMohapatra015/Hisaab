import json

import pytest

from app.config import Settings
from app.evaluation.corpus import preflight_evaluation_plan, validate_corpus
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


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "escape",
        "missing",
        "wav",
        "date",
        "money",
        "topic_type",
        "speaker_names_str",
        "speaker_names_limit",
        "previous_text_limit",
        "speech_type_bad",
    ],
)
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
    elif fault == "topic_type":
        item["topic"] = ["not-a-string"]
    elif fault == "speaker_names_str":
        item["speaker_names"] = "रमेश"
    elif fault == "speaker_names_limit":
        item["speaker_names"] = ["एक", "दो", "तीन", "चार", "पाँच"]
    elif fault == "previous_text_limit":
        item["previous_text"] = "क" * 601
    elif fault == "speech_type_bad":
        item["speech_type"] = "synthetic_unknown"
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


def test_preflight_rejects_late_invalid_context_missing_or_duplicate_variants_before_work(tmp_path):
    first = sample(tmp_path)
    second = dict(first, id="second-clip", topic="केवल v3 का विषय")
    (tmp_path / "two.json").write_text(json.dumps(second), encoding="utf-8")
    cfg = Settings(_env_file=None, gnani_mock=True, data_dir=tmp_path)

    # Late label has topic, which is invalid on prisma-v2.5
    with pytest.raises(ValueError, match="Prisma v2.5 does not support v3.0 context"):
        preflight_evaluation_plan(tmp_path, "clean", ("prisma-v2.5",), cfg)

    # Duplicate variant selection or missing variant rejected before any work
    with pytest.raises(ValueError, match="duplicate variant"):
        preflight_evaluation_plan(tmp_path, "clean,clean", ("prisma-v3.0",), cfg)
    with pytest.raises(ValueError, match="missing in corpus label"):
        preflight_evaluation_plan(tmp_path, "clean,tel8k", ("prisma-v3.0",), cfg)
