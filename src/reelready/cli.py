"""The reelready command."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .ff import VideoError, check_ffmpeg, free_name, probe, run, start

WIDTH, HEIGHT = 1080, 1920
LOUDNESS = -14.0  # A common target for social video, in LUFS.


def measure_loudness(path: Path) -> dict:
    """Listen to the whole video and return ffmpeg's loudness measurements."""
    done = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-map", "0:a:0", "-af",
                f"loudnorm=I={LOUDNESS}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    found = re.findall(r"\{[^{}]*\}", done.stderr.decode("utf-8", "replace"))
    if not found:
        raise VideoError("Could not measure the sound of this video")
    return json.loads(found[-1])


def check(info: dict, loudness: float | None) -> list[tuple[bool, str]]:
    """Compare a video with what works well on Reels, TikTok and Shorts."""
    width, height, fps = info["width"], info["height"], info["fps"]
    results = []
    upright = abs(width / height - WIDTH / HEIGHT) < 0.01
    results.append((upright, f"Shape: {width}x{height}" + ("" if upright else ", but 9:16 fills a phone screen")))
    sharp = min(width, height) >= 1080
    results.append((sharp, "Sharpness: " + ("full HD" if sharp else "less than full HD, so it can look soft")))
    smooth = 23 <= fps <= 61
    results.append((smooth, f"Frame rate: {fps:.0f} per second" + ("" if smooth else ", but 24 to 60 is safest")))
    codec = info["video_codec"] == "h264" and info["pixel_format"] in ("yuv420p", "yuvj420p")
    results.append((codec, "Format: " + ("H.264, which plays everywhere" if codec
                                        else f"{info['video_codec']}, which some apps do not accept")))
    if loudness is None:
        results.append((False, "Sound: there is none"))
    elif loudness < -60:
        results.append((False, "Sound: silent"))
    else:
        good = abs(loudness - LOUDNESS) <= 2
        word = "good level" if good else "too quiet" if loudness < LOUDNESS else "too loud"
        results.append((good, f"Sound: {word} ({loudness:.0f} LUFS, the target is {LOUDNESS:.0f})"))
    return results


def picture_filter(mode: str) -> str:
    """Write the ffmpeg filter that makes the picture 1080x1920."""
    fill = f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT}"
    fit = f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease:force_divisible_by=2"
    if mode == "crop":
        chain = f"[0:v:0]{fill}"
    elif mode == "black":
        chain = f"[0:v:0]{fit},pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2"
    else:
        chain = (f"[0:v:0]split[back][front];[back]{fill},gblur=sigma=40,eq=brightness=-0.08[soft];"
                 f"[front]{fit}[whole];[soft][whole]overlay=(W-w)/2:(H-h)/2")
    return chain + ",setsar=1,format=yuv420p"


def action(argv: list[str] | None) -> None:
    p = argparse.ArgumentParser(
        prog="reelready", description="Check a video and make it fit Reels, TikTok and Shorts."
    )
    p.add_argument("video", type=Path, help="the video to check (it is never changed)")
    p.add_argument("--check", action="store_true", help="only check, without making a new video")
    p.add_argument("--fill", choices=["blur", "crop", "black"], default="blur",
                   help="how to fill the screen: a blurred background, cropping the sides, "
                        "or black bars (default: blur)")
    args = p.parse_args(argv)
    check_ffmpeg()
    info = probe(args.video)
    sound = measure_loudness(args.video) if info["audio_codec"] else None
    loudness = float(sound["input_i"]) if sound else None  # "-inf" for silence.
    results = check(info, loudness)
    for good, text in results:
        print(f"  {'OK ' if good else 'FIX'}  {text}")
    if args.check:
        return
    # A missing or silent sound track cannot be repaired here.
    if all(good for good, text in results if text not in ("Sound: there is none", "Sound: silent")):
        print("This video is ready to post. Nothing to fix.")
        return

    print("Making a ready version...")
    output = free_name(args.video.with_name(f"{args.video.stem}-ready.mp4"))
    fps = info["fps"]
    rate = 30 if fps < 23 else min(fps, 60)
    command = ["ffmpeg", "-v", "error", "-n", "-i", str(args.video),
               "-filter_complex", picture_filter(args.fill) + f",fps={rate:.6f}[v]", "-map", "[v]"]
    if sound:
        command += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        if loudness > -60:
            command += ["-af", f"loudnorm=I={LOUDNESS}:TP=-1.5:LRA=11:measured_I={sound['input_i']}"
                        f":measured_TP={sound['input_tp']}:measured_LRA={sound['input_lra']}"
                        f":measured_thresh={sound['input_thresh']}:offset={sound['target_offset']}"]
    command += ["-c:v", "libx264", "-crf", "18", "-preset", "fast", "-movflags", "+faststart", str(output)]
    run(command)
    print(f"Video: {output}")


def main(argv: list[str] | None = None) -> int:
    return start(action, argv)
