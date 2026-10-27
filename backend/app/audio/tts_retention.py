"""Expire generated speech without touching recordings or ledger evidence."""

import math
import re
import stat
import time
from pathlib import Path

_GENERATED = re.compile(r"[0-9a-f]{64}(?:\.(?:wav|mp3)|\.[0-9a-f]{32}\.tmp)\Z")
_DAY_SECONDS = 86400


def _plain_path(path: Path, *, directory: bool) -> bool:
    """Exclude symlinks, Windows junctions and other reparse points."""
    try:
        details = path.lstat()
    except FileNotFoundError:
        return False
    if stat.S_ISLNK(details.st_mode) or getattr(details, "st_file_attributes", 0) & getattr(
        stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
    ):
        return False
    return stat.S_ISDIR(details.st_mode) if directory else stat.S_ISREG(details.st_mode)


def cleanup_tts_cache(data_dir: Path, retention_days: int, *, current_time: float | None = None) -> int:
    """Delete expired generated files by generation mtime; return file count.

    Callers must serialize this function with TTS synthesis/cache reads. The
    configured data directory is the trusted root; no linked directories beneath
    it are traversed. Cache hits must retain enough TTL for a new media URL.
    """
    if isinstance(retention_days, bool) or not isinstance(retention_days, int) or retention_days < 1:
        raise ValueError("retention_days must be a positive integer")
    timestamp = time.time() if current_time is None else current_time
    if not math.isfinite(timestamp):
        raise ValueError("current_time must be finite")
    if not _plain_path(data_dir, directory=True):
        return 0
    root = data_dir.resolve()
    cutoff = timestamp - retention_days * _DAY_SECONDS
    directories = []
    legacy = root / "tts"
    if _plain_path(legacy, directory=True):
        directories.append(legacy)
    profiles = root / "profiles"
    if _plain_path(profiles, directory=True):
        for profile in profiles.iterdir():
            if _plain_path(profile, directory=True):
                directory = profile / "tts"
                if _plain_path(directory, directory=True):
                    directories.append(directory)

    removed = 0
    for directory in directories:
        # Recheck directory ancestry before deletion as profiles can be purged
        # while a scheduled sweep is pending.
        if not _plain_path(directory.parent, directory=True) or not _plain_path(directory, directory=True):
            continue
        if not directory.resolve().is_relative_to(root):
            continue
        try:
            candidates = list(directory.iterdir())
        except FileNotFoundError:
            continue
        for path in candidates:
            if not _GENERATED.fullmatch(path.name) or not _plain_path(path, directory=False):
                continue
            try:
                if path.stat(follow_symlinks=False).st_mtime < cutoff:
                    path.unlink()
                    removed += 1
            except FileNotFoundError:
                # A concurrent profile purge is harmless.
                continue
    return removed
