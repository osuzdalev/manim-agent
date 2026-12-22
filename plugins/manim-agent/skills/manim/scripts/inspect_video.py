"""Decode a movie, measure its timeline and sound, and sample visual evidence."""

import argparse
import json
import math
import re
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw, ImageOps


def dbfs(level):
    return round(20 * math.log10(level), 2) if level > 0 else None


def audio_scan(path, video_first):
    """Check the first audio stream, keeping only running statistics."""
    with av.open(str(path)) as container:
        if not container.streams.audio:
            return None
        stream = container.streams.audio[0]
        first, samples, values = None, 0, 0
        peak = energy = 0.0
        rate = channels = None
        for frame in container.decode(stream):
            if first is None and frame.time is not None:
                first = float(frame.time)
            if rate is not None and frame.sample_rate != rate:
                raise ValueError("Audio sample rate changes midstream")
            rate, channels = frame.sample_rate, len(frame.layout.channels)
            data = frame.to_ndarray()
            fmt = data.dtype
            data = data.astype(np.float64)
            if fmt.kind == "u":
                data -= 2 ** (fmt.itemsize * 8 - 1)
            if fmt.kind in "ui":
                data /= 2 ** (fmt.itemsize * 8 - 1)
            if not np.all(np.isfinite(data)):
                raise ValueError("Nonfinite PCM samples")
            peak = max(peak, float(np.max(np.abs(data))))
            energy += float(np.sum(data**2))
            values += data.size
            samples += frame.samples
        if not samples or not rate:
            raise ValueError("Audio stream has no decodable samples")
        return {
            "codec": stream.codec_context.name,
            "sample_rate": rate,
            "channels": channels,
            "samples_per_channel": samples,
            "duration_seconds": round(samples / rate, 6),
            "start_relative_to_video": round(first - video_first, 6) if first is not None else None,
            "sample_peak_dbfs": dbfs(peak),
            "rms_dbfs": dbfs(math.sqrt(energy / values)),
            "silent": peak == 0,
        }


def scan(path):
    intervals = {"near_still": [], "near_black": [], "lit_border": []}
    starts = dict.fromkeys(intervals)

    def track(key, active, seconds):
        if active and starts[key] is None:
            starts[key] = seconds
        elif not active and starts[key] is not None:
            minimum = 1.75 if key == "near_still" else 0.24
            if seconds - starts[key] >= minimum and len(intervals[key]) < 40:
                intervals[key].append([round(starts[key], 4), round(seconds, 4)])
            starts[key] = None

    with av.open(str(path)) as container:
        if not container.streams.video:
            raise ValueError("The input has no video stream")
        stream = container.streams.video[0]
        fps = float(stream.average_rate) if stream.average_rate else None
        first = last = prev = None
        count = 0
        max_step = change_time = 0.0
        for frame in container.decode(stream):
            if frame.time is None:
                raise ValueError("Video frames have no presentation timestamps")
            time = float(frame.time)
            if last is not None and time < last:
                raise ValueError("Non-monotone video timestamps")
            if first is None:
                first = time
            last = time
            count += 1
            small = frame.reformat(width=160, height=90, format="gray").to_ndarray().astype(np.int16)
            border = max(small[0].max(), small[-1].max(), small[:, 0].max(), small[:, -1].max())
            track("lit_border", border >= 90, time - first)
            track("near_black", small.max() < 15, time - first)
            if prev is not None:
                delta = np.abs(small - prev)
                # Compression noise should not break a hold. Small pointers can
                # be missed, so these are review suggestions only.
                track("near_still", np.count_nonzero(delta >= 8) < 3, time - first)
                step = float(delta.mean())
                if step > max_step:
                    max_step, change_time = step, time - first
            prev = small
        if not count:
            raise ValueError("The video contains no decodable frames")
        duration = last - first + (1 / fps if fps else 0)
        for key in intervals:
            track(key, False, duration)
        ctx = stream.codec_context
        report = {
            "input": str(path),
            "width": ctx.width,
            "height": ctx.height,
            "nominal_fps": fps,
            "decoded_frames": count,
            "last_frame_seconds": last - first,
            "duration_estimate_seconds": duration,
            "has_audio_stream": bool(container.streams.audio),
            "codec": ctx.name,
            "pixel_format": ctx.format.name if ctx.format else None,
            "colour_matrix": {1: "bt709", 2: "untagged", 5: "bt601", 6: "bt601"}.get(int(ctx.colorspace), "other"),
            "review_intervals_seconds": intervals,
            "largest_change_seconds": round(change_time, 4),
        }
    report["audio"] = audio = audio_scan(path, first)
    notes = []
    if audio:
        if audio["silent"]:
            notes.append("Audio track contains only zero samples.")
        elif audio["sample_peak_dbfs"] >= -0.5:
            notes.append("Very little audio headroom. Inspect the loudest passage.")
        if abs(audio["duration_seconds"] - duration) > 0.12:
            notes.append("Audio and picture durations differ by more than 120 ms.")
        if abs(audio["start_relative_to_video"] or 0) > 0.12:
            notes.append("Audio begins more than 120 ms from the first picture.")
    report["notes"] = notes
    return report


def timing_report(cues, info):
    """Use actual cue midpoints and longer speech gaps as inspection targets."""
    script = json.loads(Path(cues).read_text(encoding="utf-8"))
    if not isinstance(script, dict) or not isinstance(script.get("lines"), list) or not script["lines"]:
        raise ValueError("A cue sheet needs a nonempty lines list")
    duration = script.get("duration")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0:
        raise ValueError("A cue sheet needs a positive duration")
    last = 0
    words = 0
    gaps, midpoints, dense = [], [], []
    for i, line in enumerate(script["lines"], 1):
        if not isinstance(line, list) or len(line) != 3:
            raise ValueError(f"Expected [start, end, text] for cue {i}")
        lo, hi, text = line
        if (
            any(type(x) not in (int, float) or not math.isfinite(x) for x in (lo, hi))
            or not last <= lo < hi <= duration
            or not isinstance(text, str)
            or not text.strip()
        ):
            raise ValueError(f"Invalid or overlapping cue {i}")
        midpoints.append((lo + hi) / 2)
        if not text.lstrip().startswith("["):
            words += len(re.findall(r"\w+(?:['’.-]\w+)*", text))
            if lo - last >= 1.5:
                gaps.append([last, lo])
            if len(text) / (hi - lo) > 20:
                dense.append(i)
            last = hi
        else:
            if hi - lo >= 1.5:
                gaps.append([lo, hi])
            last = hi
    if duration - last >= 1.5:
        gaps.append([last, duration])
    if abs(duration - info["duration_estimate_seconds"]) > max(0.1, 2 / (info["nominal_fps"] or 30)):
        info["notes"].append("Script duration differs from the decoded video. Check the last cue.")
    last_time = info["last_frame_seconds"]
    wanted = midpoints + [(lo + hi) / 2 for lo, hi in gaps] + [0.0, last_time]
    wanted = sorted({min(t, last_time) for t in wanted})
    if len(wanted) > 24:
        wanted = [wanted[round(i * (len(wanted) - 1) / 23)] for i in range(24)]
    return {
        "script_seconds": duration,
        "spoken_words_estimate": words,
        "script_words_per_elapsed_minute": round(words * 60 / duration, 1),
        "long_gaps_or_sound_cues": gaps,
        "caption_cues_above_20_chars_per_second": dense,
        "cue_count": len(midpoints),
    }, wanted


def inspect(path, out, count=9, times=None, cues=None):
    path, out = Path(path).expanduser().resolve(), Path(out).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f"Video not found: {path}")
    if out.exists():
        raise ValueError(f"Output already exists; choose a new review directory: {out}")
    if count is not None and not 2 <= count <= 24:
        raise ValueError("count must be between 2 and 24")
    info = scan(path)
    end = info["last_frame_seconds"]
    if cues is not None:
        if times is not None:
            raise ValueError("Choose either explicit times or a cue sheet")
        info["timing"], targets = timing_report(cues, info)
        if count is None:  # evenly, so a layout fault between two lines is not missed
            count = min(24, max(2, round(end / 2.5) + 1))
            targets = [end * i / (count - 1) for i in range(count)]
    elif times is None:
        count = count or min(24, max(2, round(end / 2.5) + 1))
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
    sheet = Image.new("RGB", (cols * tile_w, math.ceil(len(selected) / cols) * tile_h), "black")
    draw = ImageDraw.Draw(sheet)
    samples = []
    for i, (requested, actual, frame) in enumerate(selected):
        filename = f"frame-{i + 1:02d}.png"
        frame.save(out / filename)
        thumb = ImageOps.contain(frame.convert("RGB"), (tile_w - 16, tile_h - 36))
        x, y = (i % cols) * tile_w, (i // cols) * tile_h
        sheet.paste(thumb, (x + (tile_w - thumb.width) // 2, y + 6))
        draw.text((x + 10, y + tile_h - 23), f"{i + 1:02d}  {actual:.3f} s", fill="white")
        samples.append({"requested_seconds": requested, "actual_seconds": actual, "file": filename})
    sheet.save(out / "contact-sheet.jpg", quality=92)
    info["samples"] = samples
    info["review_limits"] = (
        "Review dark or still intervals in context. The motion scan uses reduced grayscale frames. "
        "PCM sample peak is not true peak or loudness. Check synchronization, legibility, sound and alpha manually."
    )
    (out / "inspection.json").write_text(json.dumps(info, indent=2) + "\n")
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="New output directory; must not exist")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--count", type=int, default=9, help="Uniform samples, 2–24 (default 9)")
    group.add_argument("--times", help="Comma-separated seconds from first frame, at most 24")
    group.add_argument(
        "--cues", type=Path, help="Timed JSON script. Review lines and gaps, up to 24 samples."
    )
    args = parser.parse_args()
    try:
        times = [float(t) for t in args.times.split(",")] if args.times is not None else None
        result = inspect(args.video, args.out, args.count, times, args.cues)
    except (ValueError, OSError, av.FFmpegError) as exc:
        parser.exit(1, f"Inspection failed: {exc}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
