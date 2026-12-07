#!/usr/bin/env python3
"""Prepare a silent, stream-copied video for OWE without changing its source."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def prepare(source_value: str, cache_value: str) -> Path:
    source = Path(source_value).resolve(strict=True)
    if not source.is_file():
        raise ValueError("video source is not a regular file")
    stat = source.stat()
    identity = f"{source}\0{stat.st_size}\0{stat.st_mtime_ns}".encode()
    key = hashlib.sha256(identity).hexdigest()
    cache = Path(cache_value)
    if cache.is_symlink():
        raise ValueError("OWE cache directory must not be a symlink")
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    if cache.is_symlink() or not cache.is_dir():
        raise ValueError("OWE cache path is not a plain directory")
    os.chmod(cache, 0o700)
    suffix = source.suffix.lower() or ".mp4"
    target = cache / f"{key}{suffix}"
    if not target.is_symlink() and target.is_file() and target.stat().st_size > 0:
        return target

    fd, temporary_value = tempfile.mkstemp(prefix=f".{key}.", suffix=suffix, dir=cache)
    os.close(fd)
    temporary = Path(temporary_value)
    try:
        command = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                   "-i", str(source), "-map", "0:v:0", "-c:v", "copy", "-an",
                   "-map_metadata", "-1"]
        if suffix in (".mp4", ".m4v", ".mov"):
            command.extend(["-movflags", "+faststart"])
        command.append(str(temporary))
        result = subprocess.run(
            command,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=120,
        )
        if result.returncode != 0 or not temporary.is_file() or temporary.stat().st_size <= 0:
            detail = result.stderr.decode("utf-8", "replace").strip()[-500:]
            raise RuntimeError(detail or "ffmpeg could not prepare a silent OWE video")
        after = source.stat()
        if (after.st_size, after.st_mtime_ns) != (stat.st_size, stat.st_mtime_ns):
            raise RuntimeError("video source changed while it was being prepared")
        os.chmod(temporary, 0o600)
        os.replace(temporary, target)
        directory_fd = os.open(cache, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        return target
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(f"usage: {argv[0]} VIDEO CACHE_DIRECTORY", file=sys.stderr)
        return 2
    try:
        print(prepare(argv[1], argv[2]))
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"prepare OWE video: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
