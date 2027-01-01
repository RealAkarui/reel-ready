"""Small helpers around ffmpeg and ffprobe."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path


class VideoError(Exception):
    """A problem to show to the user in plain words."""


def check_ffmpeg() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise VideoError(
                f"{tool} was not found. Install FFmpeg (on Windows: winget install Gyan.FFmpeg), "
                "then open a new terminal and try again"
            )


def run(args: list[str]) -> subprocess.CompletedProcess:
    """Run a command, and turn a failure into a readable error."""
    done = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True)
    if done.returncode:
        lines = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise VideoError("FFmpeg could not process this video: " + (lines[-1] if lines else "no details"))
    return done


def probe(path: Path) -> dict:
    """Return the length, picture size, frame rate and codecs of a video."""
    if not path.is_file():
        raise VideoError(f"File not found: {path}")
    done = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    data = json.loads(done.stdout)
    streams = data.get("streams", [])
    video = next(
        (s for s in streams
         if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None
    )
    if video is None:
        raise VideoError(f"{path.name} has no picture")
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    width, height = video["width"], video["height"]
    # Phones store upright videos sideways, with a note that says how to turn them.
    turn = next((d["rotation"] for d in video.get("side_data_list", []) if "rotation" in d), 0)
    if int(turn) % 180:
        width, height = height, width
    top, _, bottom = video.get("avg_frame_rate", "0/1").partition("/")
    return {
        "duration": float(data["format"].get("duration") or video.get("duration") or 0),
        "width": width,
        "height": height,
        "fps": float(top) / float(bottom or 1) if float(bottom or 1) else 0.0,
        "video_codec": video.get("codec_name"),
        "pixel_format": video.get("pix_fmt"),
        "audio_codec": audio.get("codec_name") if audio else None,
    }


def free_name(path: Path) -> Path:
    """Add a number if the file exists, so nothing is ever overwritten."""
    candidate, n = path, 2
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}-{n}{path.suffix}")
        n += 1
    return candidate


def clock(seconds: float) -> str:
    minutes, rest = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{rest:02}" if hours else f"{minutes}:{rest:02}"


def start(action, argv: list[str] | None) -> int:
    """Run a command-line action and print any problem as one clear line."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")  # Old Windows consoles cannot print Arabic names.
    try:
        action(argv)
    except (VideoError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
