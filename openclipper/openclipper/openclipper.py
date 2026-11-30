"""Command-line interface for OpenClipper."""
from __future__ import annotations

import argparse
import csv
import shutil
import subprocess
import sys
from pathlib import Path


def parse_time(value: str) -> float:
    """Parse seconds, MM:SS, or HH:MM:SS into seconds."""
    value = str(value).strip()
    if not value:
        raise ValueError("Timestamp cannot be empty")
    if ":" not in value:
        seconds = float(value)
    else:
        parts = value.split(":")
        if len(parts) not in (2, 3):
            raise ValueError(f"Invalid timestamp: {value}")
        parts = [float(p) for p in parts]
        if len(parts) == 2:
            seconds = parts[0] * 60 + parts[1]
        else:
            seconds = parts[0] * 3600 + parts[1] * 60 + parts[2]
    if seconds < 0:
        raise ValueError("Timestamp cannot be negative")
    return seconds


def require_ffmpeg() -> None:
    missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        raise RuntimeError(
            "Missing required executable(s): " + ", ".join(missing) +
            ". Install FFmpeg and make sure its bin folder is on PATH."
        )


def safe_name(value: str) -> str:
    chars = []
    for char in value.strip():
        if char.isalnum() or char in ("-", "_"):
            chars.append(char.lower())
        elif char.isspace():
            chars.append("-")
    name = "".join(chars).strip("-")
    return name[:60] or "clip"


def read_moments(csv_path: Path):
    with csv_path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"start", "end"}
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise ValueError("CSV must contain columns named: start,end (title is optional)")
        rows = []
        for line_number, row in enumerate(reader, start=2):
            try:
                start = parse_time(row.get("start", ""))
                end = parse_time(row.get("end", ""))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"CSV line {line_number}: {exc}") from exc
            if end <= start:
                raise ValueError(f"CSV line {line_number}: end must be after start")
            title = (row.get("title") or f"clip-{line_number-1}").strip()
            rows.append((start, end, title))
    if not rows:
        raise ValueError("No moments found in CSV")
    return rows


def export_clip(input_path: Path, output_path: Path, start: float, end: float,
                vertical: bool, title_overlay: bool) -> None:
    duration = end - start
    command = [
        "ffmpeg", "-hide_banner", "-y",
        "-ss", f"{start:.3f}", "-i", str(input_path),
        "-t", f"{duration:.3f}",
        "-map", "0:v:0", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
    ]
    filters = []
    if vertical:
        # Center crop to a 9:16 frame after scaling to cover the target.
        filters.append(
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920"
        )
    if title_overlay:
        # drawtext is commonly included in FFmpeg builds. Keep title safe/simple.
        filters.append(
            "drawtext=text='OpenClipper':fontcolor=white:fontsize=48:"
            "box=1:boxcolor=black@0.55:boxborderw=18:x=(w-text_w)/2:y=h*0.08"
        )
    if filters:
        command += ["-vf", ",".join(filters)]
    command.append(str(output_path))
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        message = result.stderr[-2500:] if result.stderr else "Unknown FFmpeg error"
        raise RuntimeError(f"FFmpeg failed for {output_path.name}:\n{message}")


def cmd_doctor(_args) -> int:
    missing = [name for name in ("ffmpeg", "ffprobe") if shutil.which(name) is None]
    if missing:
        print("Missing:", ", ".join(missing))
        print("Install FFmpeg and add its bin directory to PATH.")
        return 1
    print("OpenClipper environment looks ready.")
    subprocess.run(["ffmpeg", "-version"], check=False, stdout=subprocess.DEVNULL)
    return 0


def cmd_clips(args) -> int:
    require_ffmpeg()
    input_path = Path(args.input).expanduser().resolve()
    csv_path = Path(args.moments).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()
    if not input_path.is_file():
        raise FileNotFoundError(f"Input video not found: {input_path}")
    if not csv_path.is_file():
        raise FileNotFoundError(f"Moments CSV not found: {csv_path}")

    moments = read_moments(csv_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    used_names = set()

    for index, (start, end, title) in enumerate(moments, start=1):
        base = f"{index:02d}-{safe_name(title)}"
        name = base
        suffix = 2
        while name in used_names:
            name = f"{base}-{suffix}"
            suffix += 1
        used_names.add(name)
        output_path = output_dir / f"{name}.mp4"
        print(f"[{index}/{len(moments)}] {title} ({start:.1f}s–{end:.1f}s)")
        export_clip(
            input_path, output_path, start, end,
            vertical=not args.no_vertical,
            title_overlay=args.title_overlay,
        )
        print(f"  Saved: {output_path}")
    print(f"Done. Exported {len(moments)} clip(s) to {output_dir}")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="openclipper",
        description="Create short clips from videos you have permission to use."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    doctor = subparsers.add_parser("doctor", help="Check FFmpeg installation")
    doctor.set_defaults(func=cmd_doctor)

    clips = subparsers.add_parser("clips", help="Export clips from a moments CSV")
    clips.add_argument("--input", required=True, help="Path to local source video")
    clips.add_argument("--moments", required=True, help="CSV with start,end,title columns")
    clips.add_argument("--output", default="output", help="Output folder (default: output)")
    clips.add_argument("--no-vertical", action="store_true", help="Keep source aspect ratio")
    clips.add_argument("--title-overlay", action="store_true", help="Add a small OpenClipper title overlay")
    clips.set_defaults(func=cmd_clips)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, RuntimeError, FileNotFoundError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
