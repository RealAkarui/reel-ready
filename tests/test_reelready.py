import subprocess

import pytest

from reelready.cli import check, main, measure_loudness
from reelready.ff import probe

GOOD = {"width": 1080, "height": 1920, "fps": 30, "video_codec": "h264", "pixel_format": "yuv420p"}


def make(path, size="640x360", sound=True):
    command = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=30:d=4"]
    if sound:
        command += ["-f", "lavfi", "-i", "sine=frequency=440:duration=4", "-af", "volume=-15dB", "-c:a", "aac"]
    subprocess.run([*command, "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


def test_good_video_passes():
    assert all(good for good, _ in check(GOOD, -14))


@pytest.mark.parametrize("change, loudness", [
    ({"width": 1920, "height": 1080}, -14), ({"width": 540, "height": 960}, -14), ({"fps": 15}, -14),
    ({"video_codec": "hevc"}, -14), ({}, -30), ({}, -5), ({}, None), ({}, float("-inf")),
])
def test_finds_each_problem(change, loudness):
    assert [good for good, _ in check(GOOD | change, loudness)].count(False) == 1


@pytest.mark.parametrize("fill", ["blur", "crop", "black"])
def test_fixes_a_wide_quiet_video(tmp_path, fill):
    video = make(tmp_path / "my تجربة & clip.mp4")
    before = video.read_bytes()
    assert main([str(video), "--fill", fill]) == 0
    assert video.read_bytes() == before
    output = video.with_name(f"{video.stem}-ready.mp4")
    info = probe(output)
    assert (info["width"], info["height"]) == (1080, 1920)
    assert info["duration"] == pytest.approx(4, abs=0.2)
    loudness = float(measure_loudness(output)["input_i"])
    assert all(good for good, _ in check(info, loudness))


def test_video_without_sound(tmp_path):
    video = make(tmp_path / "quiet.mp4", sound=False)
    assert main([str(video)]) == 0
    assert probe(tmp_path / "quiet-ready.mp4")["audio_codec"] is None


def test_check_makes_no_video(tmp_path, capsys):
    video = make(tmp_path / "a.mp4")
    assert main([str(video), "--check"]) == 0
    assert "FIX" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == [video]


def test_missing_file(tmp_path, capsys):
    assert main([str(tmp_path / "none.mp4")]) == 1
    assert "File not found" in capsys.readouterr().err
