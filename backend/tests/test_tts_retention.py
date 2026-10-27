import os
from types import SimpleNamespace

import pytest

from app.audio import tts_retention
from app.audio.tts_retention import cleanup_tts_cache

NOW = 1800000000.0
DAY = 86400
KEY = "a" * 64


def cached(directory, filename, age_days):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    path.write_bytes(b"synthetic audio")
    timestamp = NOW - age_days * DAY
    os.utime(path, (timestamp, timestamp))
    return path


def test_expires_only_generated_audio_and_abandoned_atomic_writes(tmp_path):
    tts = tmp_path / "profiles" / "synthetic-profile" / "tts"
    old_wav = cached(tts, f"{KEY}.wav", 31)
    old_mp3 = cached(tts, f"{'b' * 64}.mp3", 31)
    abandoned = cached(tts, f"{KEY}.{'c' * 32}.tmp", 31)
    recent = cached(tts, f"{'d' * 64}.wav", 1)
    boundary = cached(tts, f"{'e' * 64}.wav", 30)
    unrelated = cached(tts, "notes.wav", 31)
    recording = cached(tts.parent / "audio", f"{KEY}.wav", 31)
    nested = cached(tts / "nested", f"{KEY}.wav", 31)
    database = cached(tmp_path, "hisaab.db", 31)
    assert cleanup_tts_cache(tmp_path, 30, current_time=NOW) == 3
    assert not any(path.exists() for path in (old_wav, old_mp3, abandoned))
    assert all(path.exists() for path in (recent, boundary, unrelated, recording, nested, database))
    assert cleanup_tts_cache(tmp_path, 30, current_time=NOW) == 0


def test_legacy_diagnostic_cache_is_also_expired(tmp_path):
    old = cached(tmp_path / "tts", f"{KEY}.wav", 31)
    assert cleanup_tts_cache(tmp_path, 30, current_time=NOW) == 1
    assert not old.exists()


@pytest.mark.parametrize("days", [0, -1, True, 1.5])
def test_invalid_retention_rejected(tmp_path, days):
    with pytest.raises(ValueError, match="retention_days"):
        cleanup_tts_cache(tmp_path, days, current_time=NOW)


@pytest.mark.parametrize("clock", [float("nan"), float("inf"), float("-inf")])
def test_invalid_clock_rejected(tmp_path, clock):
    with pytest.raises(ValueError, match="current_time"):
        cleanup_tts_cache(tmp_path, 30, current_time=clock)


def test_missing_storage_is_a_noop(tmp_path):
    assert cleanup_tts_cache(tmp_path / "missing", 30, current_time=NOW) == 0


@pytest.mark.parametrize("level", ["profiles", "profile", "tts", "file", "legacy"])
def test_windows_reparse_points_are_skipped_without_symlink_privilege(tmp_path, monkeypatch, level):
    directory = tmp_path / "profiles" / "p" / "tts"
    path = cached(directory, f"{KEY}.wav", 31)
    legacy = cached(tmp_path / "tts", f"{'b' * 64}.wav", 31)
    guarded = {
        "profiles": tmp_path / "profiles",
        "profile": directory.parent,
        "tts": directory,
        "file": path,
        "legacy": legacy.parent,
    }[level]
    original_lstat = type(path).lstat
    reparse_flag = 0x400
    monkeypatch.setattr(tts_retention.stat, "FILE_ATTRIBUTE_REPARSE_POINT", reparse_flag, raising=False)

    def flagged_lstat(candidate):
        details = original_lstat(candidate)
        if candidate == guarded:
            return SimpleNamespace(st_mode=details.st_mode, st_file_attributes=reparse_flag)
        return details

    monkeypatch.setattr(type(path), "lstat", flagged_lstat)
    assert cleanup_tts_cache(tmp_path, 30, current_time=NOW) == 1
    if level == "legacy":
        assert legacy.exists() and not path.exists()
    else:
        assert path.exists() and not legacy.exists()


@pytest.mark.parametrize("linked_level", ["profiles", "profile", "tts", "file", "legacy"])
def test_linked_paths_are_never_followed(tmp_path, linked_level):
    root = tmp_path / "data"
    root.mkdir()
    external = tmp_path / "external"
    target = cached(external, f"{KEY}.wav", 31)
    paths = {
        "profiles": root / "profiles",
        "profile": root / "profiles" / "p",
        "tts": root / "profiles" / "p" / "tts",
        "file": root / "profiles" / "p" / "tts" / f"{KEY}.wav",
        "legacy": root / "tts",
    }
    link = paths[linked_level]
    link.parent.mkdir(parents=True, exist_ok=True)
    # Profiles/profile links need matching nested target paths so a traversal
    # would actually discover the expired generated file.
    if linked_level == "profiles":
        target = cached(external / "p" / "tts", f"{KEY}.wav", 31)
    elif linked_level == "profile":
        target = cached(external / "tts", f"{KEY}.wav", 31)
    try:
        link.symlink_to(
            target if linked_level == "file" else external, target_is_directory=linked_level != "file"
        )
    except OSError:
        pytest.skip("Host does not permit symlink creation")
    assert cleanup_tts_cache(root, 30, current_time=NOW) == 0
    assert target.exists() and link.is_symlink()
