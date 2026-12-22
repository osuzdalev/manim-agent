"""Turn captured images and animations into pictures an agent can open. Runs in the render environment."""

import json
import sys
from pathlib import Path

FRAMES, WIDE = 12, 1600


def moving(path):
    """Every frame's time and picture, small, from a GIF, WebP or video."""
    from PIL import Image, ImageSequence

    if path.suffix.lower() in (".gif", ".webp", ".png"):
        with Image.open(path) as film:
            t = 0.0
            for frame in ImageSequence.Iterator(film):
                wait = frame.info.get("duration", 100) / 1000
                yield t, wait, frame.convert("RGB")
                t += wait
        return
    import av

    with av.open(str(path)) as film:
        stream = film.streams.video[0]
        wait = float(1 / (stream.average_rate or 25))
        for frame in film.decode(stream):
            yield frame.time or 0.0, wait, frame.to_image()


def sample(path, sheet):
    """A sheet of moments chosen by how much changed, and the times when the picture moves."""
    import numpy as np
    from PIL import Image, ImageDraw

    times, small, last, end = [], [], None, 0.0
    for t, wait, frame in moving(path):
        now = np.asarray(frame.resize((96, 54)), float)
        times.append(t)
        small.append(0.0 if last is None else float(np.abs(now - last).mean()))
        last, end = now, t + wait
    if len(times) < 2:
        return None
    # Half of the samples follow the clock and half follow the change, so a quick move is not missed.
    change = np.cumsum(small) / max(sum(small), 1e-9)
    clock = np.asarray(times) / max(times[-1], 1e-9)
    picks = {int(np.searchsorted(change + clock, 2 * k / (FRAMES - 1) - 1e-9)) for k in range(FRAMES)}
    picks = sorted(min(p, len(times) - 1) for p in picks)
    cells = []
    for i, (t, _, frame) in enumerate(moving(path)):
        if i in picks:
            frame.thumbnail((480, 480))
            cell = Image.new("RGB", (frame.width, frame.height + 22), "white")
            cell.paste(frame, (0, 22))
            ImageDraw.Draw(cell).text((6, 5), f"{t:.2f} s", fill="black")
            cells.append(cell)
    across = 3 if cells[0].width > cells[0].height else 4
    w, h = cells[0].size
    out = Image.new("RGB", (across * w, -(-len(cells) // across) * h), "white")
    for i, cell in enumerate(cells):
        out.paste(cell, (i % across * w, i // across * h))
    out.save(sheet)
    spans, floor = [], max(0.4, 0.15 * max(small))
    for t, d in zip(times, small, strict=True):
        if d > floor:
            if spans and t - spans[-1][1] < 0.3:
                spans[-1][1] = t
            else:
                spans.append([t, t])
    return end, spans


def look(folder):
    from PIL import Image

    data = json.loads((folder / "source.json").read_text(encoding="utf-8"))
    for block in data["blocks"]:
        path = folder / block["file"] if block.get("file") else None
        if path is None or not path.is_file():
            continue
        if path.suffix in (".svg", ".json"):
            print(f"{block['id']}  {path}\n  read this file: it is text, and its shapes and timings are in it")
            continue
        view = folder / "media" / f"{block['id']}-look.png"
        try:
            found = sample(path, view) if block["kind"] in ("video", "animation") else None
            if found:
                end, spans = found
                print(f"{block['id']}  {view}\n  {end:.1f} s, moving at " + (", ".join(f"{a:.1f}-{b:.1f} s" for a, b in spans) or "no time"))
                continue
            with Image.open(path) as image:
                size = image.size
                image = image.convert("RGBA")
                paper = Image.new("RGBA", image.size, "white")
                paper.alpha_composite(image)
                paper.thumbnail((WIDE, WIDE))
                paper.convert("RGB").save(view)
            print(f"{block['id']}  {view}\n  still image, {size[0]}x{size[1]}")
        except (OSError, ValueError) as exc:
            print(f"{block['id']}  {path}\n  could not be read here ({exc}). Open it in a browser")


if __name__ == "__main__":
    look(Path(json.loads(sys.stdin.read())["folder"]))
