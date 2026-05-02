# Video Metadata Stripper

Command-line tool that wipes metadata out of video files: container tags, per-stream tags, chapters, encoder info. Point it at one file, several files, or a whole folder.

Under the hood it just drives FFmpeg, so you need FFmpeg on your PATH and Python 3.10+.

## Installing FFmpeg on Windows

1. Grab a build from [ffmpeg.org](https://ffmpeg.org/download.html) (the `ffmpeg-release-essentials.zip` is fine).
2. Unzip it somewhere, say `C:\ffmpeg`.
3. Add `C:\ffmpeg\bin` to PATH: Win+R → `sysdm.cpl` → Advanced → Environment Variables → edit `Path`.
4. Open a fresh terminal and check `ffmpeg -version`.

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py video.mp4                     # -> video_clean.mp4 next to the source
python main.py video.mp4 -o result.mp4       # custom output name
python main.py a.mp4 b.mp4 c.mp4             # several files
python main.py videos/                        # whole folder
python main.py videos/ --output-dir cleaned/  # folder + output dir
python main.py video.mp4 --check              # just show metadata, don't touch the file
```

By default it **re-encodes** the video. That's slow (minutes), but it scrubs everything down to codec-level data. If you only care about container tags and want it done in seconds, add `--fast` — streams are copied as-is:

```bash
python main.py video.mp4 --fast
```

## Flags

| Flag | Default | Meaning |
|------|---------|---------|
| `-o`, `--output` | — | output path (single file only) |
| `--output-dir` | — | directory for results |
| `--fast` | off | stream copy, no re-encode |
| `--check` | off | show metadata only |
| `--video-codec` | `libx264` | video codec when re-encoding |
| `--audio-codec` | `aac` | audio codec when re-encoding |
| `--crf` | `18` | quality, 0 = lossless … 51 = worst |
| `-v`, `--verbose` | off | show FFmpeg output |

## License

MIT.
