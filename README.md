# Reel Ready

Check a video before you post it, and make it fit Instagram Reels, TikTok and YouTube Shorts. It runs on your own computer, it is free, and your video is not uploaded anywhere.

![The same wide video with a blurred background, cropped, and with black bars](docs/fills.png)

*A wide video made upright with `--fill blur`, `crop` and `black`.*

- Checks the shape, sharpness, frame rate, format and loudness, and says what is wrong in plain words
- Makes an upright 1080x1920 version that fills a phone screen
- Brings quiet or loud sound to a normal level
- Never changes your original video or overwrites a file

## Install

### Windows

Open **Terminal** from the Start menu and run these one at a time:

```
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Close Terminal, open it again, and run:

```
py -m pip install https://github.com/RealAkarui/reel-ready/archive/refs/heads/main.zip
```

### Mac and Linux

Install [Python](https://www.python.org/downloads/) 3.10 or newer and [FFmpeg](https://ffmpeg.org/download.html), then run:

```
python3 -m pip install https://github.com/RealAkarui/reel-ready/archive/refs/heads/main.zip
```

## Use

**Windows, without typing:** download [drag-video-here.bat](drag-video-here.bat) (open it and click the download button), then drag your video onto it.

**With a command:**

```
py -m reelready myvideo.mp4
```

On Mac and Linux, write `python3` instead of `py`.

It prints a short report, such as:

```
  FIX  Shape: 1280x720, but 9:16 fills a phone screen
  FIX  Sharpness: less than full HD, so it can look soft
  OK   Frame rate: 30 per second
  OK   Format: H.264, which plays everywhere
  FIX  Sound: too quiet (-29 LUFS, the target is -14)
```

If something needs fixing, you get `myvideo-ready.mp4` next to your video.

| Option | What it does | Default |
| --- | --- | --- |
| `--check` | Only show the report | off |
| `--fill` | `blur` adds a blurred background, `crop` cuts the sides, `black` adds black bars | `blur` |

## Known limits

- Making a small video bigger does not add detail. It will have the right size but not look sharper.
- `--fill crop` always keeps the middle, even if the person stands at the side.
- The targets are common, safe values, not official rules. Each app has its own and changes them.
- HDR videos from newer phones may look paler after fixing.
- It does not check the video's length or what is in it.

## بالعربي

أداة مجانية تفحص الفيديو قبل النشر وتجهزه للريلز وتيك توك وشورتس، وتشتغل على جهازك بدون رفع الفيديو لأي موقع.

1. ثبّت Python و FFmpeg بأوامر `winget` الموجودة فوق
2. ثبّت الأداة بأمر `pip install` الموجود فوق
3. اكتب `py -m reelready myvideo.mp4`

## Help out

Found a bug? [Open an issue](https://github.com/RealAkarui/reel-ready/issues). To work on the code:

```
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE)
