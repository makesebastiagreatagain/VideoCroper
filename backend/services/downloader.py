"""
YouTube downloader service using yt-dlp.

Downloads the best available video+audio stream (max 1080p) and returns:
  - Path to the downloaded .mp4 file
  - Metadata dict (title, duration, heatmap, description, subtitles)

403 / LibreSSL compatibility note
-----------------------------------
Python 3.9's system SSL on macOS uses LibreSSL which is incompatible with
YouTube's DASH CDN (separate video+audio streams). We therefore prefer
combined video+audio formats (e.g. format 18) which use a different CDN path
and do not trigger 403. Quality is capped at whatever YouTube provides as a
combined stream (typically 360p–720p), which is still plenty for 9:16 cropping.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path


# ──────────────────────── yt-dlp binary resolution ───────────────────────────

def _find_ytdlp() -> str:
    # ── Priority 1: standalone macOS binary (bundles Python 3.12 + OpenSSL)
    #    Download once with:
    #    curl -L https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos \
    #         -o ~/bin/yt-dlp-standalone && chmod +x ~/bin/yt-dlp-standalone
    standalone = os.path.expanduser("~/bin/yt-dlp-standalone")
    if os.path.isfile(standalone) and os.access(standalone, os.X_OK):
        return standalone

    # ── Priority 2: any yt-dlp on $PATH
    found = shutil.which("yt-dlp")
    if found:
        return found

    # ── Priority 3: pip-installed locations (Python 3.9 – 3.12)
    candidates = [
        os.path.expanduser("~/Library/Python/3.9/bin/yt-dlp"),
        os.path.expanduser("~/Library/Python/3.10/bin/yt-dlp"),
        os.path.expanduser("~/Library/Python/3.11/bin/yt-dlp"),
        os.path.expanduser("~/Library/Python/3.12/bin/yt-dlp"),
        os.path.expanduser("~/.local/bin/yt-dlp"),
        "/usr/local/bin/yt-dlp",
        "/opt/homebrew/bin/yt-dlp",
    ]
    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    raise FileNotFoundError(
        "yt-dlp not found. Run: python3 -m pip install -U yt-dlp\n"
        "Or download the standalone binary:\n"
        "  curl -L https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos "
        "-o ~/bin/yt-dlp-standalone && chmod +x ~/bin/yt-dlp-standalone"
    )


YTDLP = _find_ytdlp()


# ──────────────────────────── subprocess env ─────────────────────────────────

def _subprocess_env() -> dict:
    env = os.environ.copy()
    extra = [
        os.path.expanduser("~/bin"),
        os.path.expanduser("~/Library/Python/3.9/bin"),
        os.path.expanduser("~/Library/Python/3.10/bin"),
        os.path.expanduser("~/Library/Python/3.11/bin"),
        os.path.expanduser("~/Library/Python/3.12/bin"),
        os.path.expanduser("~/.local/bin"),
        "/usr/local/bin",
        "/opt/homebrew/bin",
    ]
    existing = env.get("PATH", "")
    env["PATH"] = ":".join(extra) + (":" + existing if existing else "")
    env["PYTHONWARNINGS"] = "ignore"
    return env


ENV = _subprocess_env()


# ──────────────────────────── helpers ────────────────────────────────────────

def _clean_errors(stderr: str) -> str:
    """Return only ERROR: lines from yt-dlp stderr, stripping deprecation noise."""
    error_lines = [
        ln for ln in stderr.splitlines()
        if ln.strip().startswith("ERROR:")
    ]
    return "\n".join(error_lines).strip() or stderr.strip()


def _run(cmd: list, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=ENV)


# ──────────────────────── validation ─────────────────────────────────────────

def _validate_video(url: str) -> dict:
    """
    Fetch video metadata and verify that real video streams exist.
    Raises RuntimeError with a clear user-facing message on failure.
    """
    result = _run([
        YTDLP,
        "--dump-json",
        "--no-playlist",
        "--no-warnings",
        "--no-check-formats",
        url,
    ], timeout=60)

    metadata: dict = {}
    for line in result.stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                metadata = json.loads(line)
                break
            except json.JSONDecodeError:
                continue

    if not metadata:
        err = _clean_errors(result.stderr)
        lo = err.lower()
        if "private" in lo:
            raise RuntimeError("❌ This video is private. Please use a public YouTube video.")
        if "removed" in lo or "unavailable" in lo:
            raise RuntimeError("❌ This video has been removed or is unavailable on YouTube.")
        if "sign in" in lo or "age-restricted" in lo:
            raise RuntimeError("❌ This video is age-restricted or requires sign-in.")
        if "reload" in lo or "403" in lo or "precondition" in lo:
            raise RuntimeError(
                "❌ This video is unavailable or deleted. Please try a different public YouTube URL."
            )
        raise RuntimeError(
            "❌ Could not fetch this video. Please check the URL and try again.\n\n"
            f"Details: {err[-300:]}"
        )

    # Reject storyboard-only (deleted/image-only) videos
    formats = metadata.get("formats", [])
    has_video = any(
        f.get("vcodec", "none") not in ("none", None, "")
        and f.get("ext") not in ("mhtml",)
        for f in formats
    )
    if not has_video:
        raise RuntimeError(
            "❌ No downloadable video stream found. The video may be deleted, "
            "region-locked, or a live stream."
        )

    duration = metadata.get("duration") or 0
    if duration < 30:
        raise RuntimeError(
            f"❌ Video is too short ({int(duration)}s). Please use a video at least 30 seconds long."
        )

    return metadata


# ──────────────────────── download strategies ─────────────────────────────────

# Format preference order — all prefer combined a/v streams which avoid DASH 403:
#   1. best combined mp4 up to 1080p
#   2. best combined mp4 any height
#   3. best combined stream any format
#   4. absolute best (last resort)
_FORMAT_TRIES = [
    "best[ext=mp4][height<=1080]",
    "best[ext=mp4]",
    "best[height<=1080]",
    "best",
]

_BASE_FLAGS = [
    "--no-playlist",
    "--no-warnings",
    "--no-part",                               # no .part temp files
    "--retries", "3",
    "--fragment-retries", "3",
]

_SUBTITLE_FLAGS = [
    "--write-subs",
    "--write-auto-subs",
    "--sub-langs", "en",
    "--convert-subs", "srt",
]


def download_video(url: str, output_dir: Path) -> tuple[Path, dict]:
    """
    Validate then download a YouTube video. Returns (video_path, metadata).
    Tries multiple format selectors to maximise compatibility.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1 — validate
    metadata = _validate_video(url)

    # Step 2 — download: try each format selector until one works
    video_template = str(output_dir / "source.%(ext)s")
    last_error = ""
    success = False

    # Try with subtitles first
    for fmt in _FORMAT_TRIES:
        cmd = [YTDLP] + _BASE_FLAGS + _SUBTITLE_FLAGS + [
            "-f", fmt,
            "--merge-output-format", "mp4",
            "-o", video_template,
            url,
        ]
        result = _run(cmd, timeout=600)

        if result.returncode == 0:
            success = True
            break  # success

        err = _clean_errors(result.stderr)
        last_error = err

        # If the format simply isn't available, try the next one
        if "Requested format is not available" in err or "not available" in err.lower():
            continue

        # Hard stop for unrecoverable errors
        if "403" in err or "Forbidden" in err:
            # Try without merge on the next iteration (no ffmpeg needed for combined)
            continue

        # Any other error — try next format
        continue

    # If failed, retry without subtitles
    if not success:
        last_error = ""
        for fmt in _FORMAT_TRIES:
            cmd = [YTDLP] + _BASE_FLAGS + [
                "-f", fmt,
                "--merge-output-format", "mp4",
                "-o", video_template,
                url,
            ]
            result = _run(cmd, timeout=600)

            if result.returncode == 0:
                success = True
                break

            err = _clean_errors(result.stderr)
            last_error = err

            if "Requested format is not available" in err or "not available" in err.lower():
                continue
            if "403" in err or "Forbidden" in err:
                continue
            continue

    if not success:
        # All formats failed
        raise RuntimeError(
            "❌ Download failed for all format options.\n\n"
            f"Details: {last_error[-400:]}"
        )

    # Step 3 — find the file
    video_files = (
        list(output_dir.glob("source*.mp4"))
        or list(output_dir.glob("source*.mkv"))
        or list(output_dir.glob("source*.webm"))
    )
    if not video_files:
        raise RuntimeError(
            "❌ Download seemed to succeed but no video file was found. "
            "Please try a different video."
        )

    # Attach subtitle path if available
    srt_files = list(output_dir.glob("*.srt"))
    if srt_files:
        metadata["_local_srt"] = str(srt_files[0])

    return video_files[0], metadata
