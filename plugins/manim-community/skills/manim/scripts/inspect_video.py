#!/usr/bin/env python3
"""Decode a local video and write bounded timestamped samples for visual review."""
import argparse
import json
import math
from pathlib import Path

import av
from PIL import Image, ImageDraw, ImageOps


def scan(path):
    with av.open(str(path)) as container:
        if not container.streams.video:
            raise ValueError("The input has no video stream")
        stream = container.streams.video[0]
        fps = float(stream.average_rate) if stream.average_rate else None
        first = last = None
        count = 0
        for frame in container.decode(stream):
            if frame.time is None:
                raise ValueError("Video frames have no presentation timestamps")
            first = float(frame.time) if first is None else first
            last = float(frame.time)
            count += 1
        if not count:
            raise ValueError("The video contains no decodable frames")
        return {
            "input": str(path), "width": stream.width, "height": stream.height,
            "nominal_fps": fps, "decoded_frames": count,
            "last_frame_seconds": last - first,
            "duration_estimate_seconds": last - first + (1 / fps if fps else 0),
            "has_audio_stream": bool(container.streams.audio),
            "codec": stream.codec_context.name,
            "pixel_format": stream.codec_context.format.name,
        }


def inspect(path, out, count=9, times=None):
    path, out = Path(path).expanduser().resolve(), Path(out).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f"Video not found: {path}")
    if out.exists():
        raise ValueError(f"Output already exists; choose a new review directory: {out}")
    if not 2 <= count <= 24:
        raise ValueError("count must be between 2 and 24")
    info = scan(path)
    end = info["last_frame_seconds"]
    if times is None:
        targets = [end * i / (count - 1) for i in range(count)]
    else:
        if not 1 <= len(times) <= 24:
            raise ValueError("Provide 1 to 24 sample times")
        if any(not math.isfinite(t) or t < 0 or t > end for t in times):
            raise ValueError(f"Sample times must lie between 0 and {end:.6f} seconds")
        targets = sorted(set(times))
    # Keep at most 24 requested frames in memory, never the entire decoded movie.
    selected = []
    with av.open(str(path)) as container:
        origin = None
        index = 0
        for frame in container.decode(video=0):
            origin = float(frame.time) if origin is None else origin
            time = float(frame.time) - origin
            while index < len(targets) and time + 1e-9 >= targets[index]:
                selected.append((targets[index], time, frame.to_image()))
                index += 1
            if index == len(targets):
                break
    if len(selected) != len(targets):
        raise ValueError("Unable to decode all requested timestamps")
    out.mkdir(parents=True, exist_ok=False)
    cols = min(3, len(selected))
    tile_w, tile_h = 480, 310
    sheet = Image.new("RGB", (cols * tile_w, math.ceil(len(selected) / cols) * tile_h), "#141922")
    draw = ImageDraw.Draw(sheet)
    samples = []
    for i, (requested, actual, frame) in enumerate(selected):
        filename = f"frame-{i + 1:02d}.png"
        frame.save(out / filename)
        thumb = ImageOps.contain(frame.convert("RGB"), (tile_w - 16, tile_h - 36))
        x, y = (i % cols) * tile_w, (i // cols) * tile_h
        sheet.paste(thumb, (x + (tile_w - thumb.width) // 2, y + 6))
        draw.text((x + 10, y + tile_h - 23), f"{i+1:02d}  {actual:.3f} s", fill="white")
        samples.append({"requested_seconds": requested, "actual_seconds": actual, "file": filename})
    sheet.save(out / "contact-sheet.jpg", quality=92)
    info["samples"] = samples
    info["review_limits"] = "RGB still samples do not establish motion quality, audio sync, or alpha correctness."
    (out / "inspection.json").write_text(json.dumps(info, indent=2) + "\n")
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New output directory; must not exist")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--count", type=int, default=9, help="Uniform samples, 2–24 (default 9)")
    group.add_argument("--times", help="Comma-separated seconds from first frame, at most 24")
    args = parser.parse_args()
    try:
        times = [float(t) for t in args.times.split(",")] if args.times is not None else None
        result = inspect(args.video, args.out, args.count, times)
    except (ValueError, OSError, av.FFmpegError) as exc:
        parser.exit(1, f"Inspection failed: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
