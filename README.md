# OpenClipper

OpenClipper is a small, open-source starter tool for turning **videos you have permission to use** into short vertical clips.

It is intentionally a simple first version:
- Reads a local video file.
- Uses a CSV file of selected moments (start/end/title).
- Exports separate MP4 clips.
- Optionally formats clips for 9:16 vertical video.
- Can optionally add a simple title overlay.

This project does **not** automatically discover viral moments yet. It gives you a dependable first clipping workflow that can later be extended with transcription, highlight scoring, a review dashboard, and campaign analytics.

## Requirements

- Python 3.10+
- FFmpeg and FFprobe installed and available on your PATH

Check installation:

```bash
ffmpeg -version
ffprobe -version
```

## Quick start

1. Download and unzip this project.
2. Open a terminal in the project folder.
3. (Recommended) Create a virtual environment:

### Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

4. Install the project:

```bash
pip install -e .
```

5. Try the example moments file:

```bash
openclipper clips --input "your_video.mp4" --moments examples/moments.csv --output output
```

You can also run it without installing:

```bash
python -m openclipper clips --input "your_video.mp4" --moments examples/moments.csv --output output
```

## Moments CSV format

Create a CSV with these columns:

```csv
start,end,title
00:01:12,00:01:38,Close fight
00:04:05,00:04:30,Funny reaction
```

`start` and `end` accept seconds or `HH:MM:SS` / `MM:SS` timestamps. Each row produces one clip.

## Commands

### Export clips

```bash
openclipper clips --input video.mp4 --moments moments.csv --output clips
```

### Keep the original landscape frame

```bash
openclipper clips --input video.mp4 --moments moments.csv --output clips --no-vertical
```

### Add a title overlay

```bash
openclipper clips --input video.mp4 --moments moments.csv --output clips --title-overlay
```

### Check FFmpeg availability

```bash
openclipper doctor
```

## Important

- Only process videos you own or have permission to download, edit, and publish.
- Follow the source platform's terms and the creator's campaign rules.
- This starter tool does not upload or publish videos automatically.
- Review each clip before posting. Automated cropping may miss important action in some videos.
- Never promise a creator a particular number of views or earnings.

## Roadmap

- Optional transcription and transcript-based candidate suggestions.
- Better speaker/action-aware vertical cropping.
- Clip review dashboard.
- Campaign tracking and performance reports.
- Creator consent and campaign metadata workflow.

## Contributing

Issues and pull requests are welcome. Please include a sample command, expected behavior, and relevant FFmpeg output when reporting a bug.

## License

MIT. See `LICENSE`.
