"""Join finished scenes into one film. Copies the picture, levels the sound once, writes one subtitle file."""

import json
import sys
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

RATE = 48_000


def sound(path, samples):
    """Stereo audio cut or padded to the exact length of its picture, so chapters never drift."""
    parts = []
    with av.open(str(path)) as src:
        if src.streams.audio:
            convert = av.AudioResampler(format="fltp", layout="stereo", rate=RATE)
            for frame in src.decode(audio=0):
                parts += [f.to_ndarray() for f in convert.resample(frame)]
            parts += [f.to_ndarray() for f in convert.resample(None)]
    out = np.zeros((2, samples), np.float32)
    if parts:
        x = np.concatenate(parts, axis=1)[:, :samples]
        out[:, : x.shape[1]] = x
    return out


def levelled(audio, target):
    """EBU R128 loudness through FFmpeg's own filter, bundled with PyAV."""
    if not np.any(np.abs(audio) > 1e-5):
        return audio
    graph = av.filter.Graph()
    source = graph.add_abuffer(sample_rate=RATE, format="fltp", layout="stereo", time_base=Fraction(1, RATE))
    chain = [source, graph.add("loudnorm", f"I={target}:TP=-1.5:LRA=11"), graph.add("aresample", str(RATE)),
             graph.add("aformat", "sample_fmts=fltp:channel_layouts=stereo"), graph.add("abuffersink")]  # fmt: skip
    graph.link_nodes(*chain).configure()
    out = []

    def drain():
        while True:
            try:
                out.append(chain[-1].pull().to_ndarray())
            except (av.error.BlockingIOError, av.error.EOFError):
                return

    for i in range(0, audio.shape[1], RATE):
        frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(audio[:, i : i + RATE]), format="fltp", layout="stereo")
        frame.sample_rate, frame.pts, frame.time_base = RATE, i, Fraction(1, RATE)
        source.push(frame)
        drain()
    source.push(None)
    drain()
    x = np.concatenate(out, axis=1)
    fixed = np.zeros_like(audio)
    n = min(x.shape[1], audio.shape[1])
    fixed[:, :n] = x[:, :n]
    return fixed


def clock(t):
    ms = round(t * 1000)
    return f"{ms // 3_600_000:02}:{ms // 60_000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def join(movies, sheets, target, loudness):
    """Write target.mp4 and target.srt. Every movie must share one size, rate and codec."""
    target = Path(target)
    partial = target.with_name(f".{target.stem}.partial.mp4")
    offset, tracks, rows, shape, packets = 0.0, [], [], None, []
    try:
        with av.open(str(partial), "w", options={"movflags": "+faststart"}) as out:
            video = voice = None
            for movie, sheet in zip(movies, sheets, strict=True):
                with av.open(str(movie)) as src:
                    stream = src.streams.video[0]
                    kind = (stream.width, stream.height, stream.base_rate, stream.codec_context.name, int(stream.codec_context.colorspace))
                    if shape not in (None, kind):
                        raise ValueError(f"{movie} is {kind}, the others are {shape}. Render every scene again.")
                    if video is None:
                        shape = kind
                        video = out.add_stream_from_template(stream)
                        voice = out.add_stream("aac", rate=RATE, layout="stereo")
                        voice.bit_rate = 192_000
                    step = 1 / float(stream.base_rate)
                    count = 0
                    base = round(offset / stream.time_base)
                    for packet in src.demux(stream):
                        if packet.dts is None:
                            continue
                        packet.pts += base
                        packet.dts += base
                        packets.append((float(packet.dts * packet.time_base), packet))
                        packet.stream = video
                        count += 1
                length = count * step
                mix = Path(movie).with_name("mix.wav")  # before any lossy encoding
                tracks.append(sound(mix if mix.is_file() else movie, round((offset + length) * RATE) - round(offset * RATE)))
                if sheet and Path(sheet).is_file():
                    for a, b, text in json.loads(Path(sheet).read_text(encoding="utf-8"))["lines"]:
                        rows.append(f"{len(rows) + 1}\n{clock(offset + a)} --> {clock(offset + b)}\n{text}\n")
                offset += length
            audio = levelled(np.concatenate(tracks, axis=1), loudness)
            for i in range(0, audio.shape[1], 1024):
                frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(audio[:, i : i + 1024]), format="fltp", layout="stereo")
                frame.sample_rate, frame.pts, frame.time_base = RATE, i, Fraction(1, RATE)
                packets += [(i / RATE, p) for p in voice.encode(frame)]
            packets += [(audio.shape[1] / RATE, p) for p in voice.encode(None)]
            for _, packet in sorted(packets, key=lambda item: item[0]):  # picture and sound side by side, for streaming
                out.mux(packet)
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    if rows:
        target.with_suffix(".srt").write_text("\n".join(rows), encoding="utf-8")
    return offset


if __name__ == "__main__":
    request = json.loads(sys.stdin.read())
    try:
        seconds = join(request["movies"], request["sheets"], request["target"], request["loudness"])
    except (ValueError, OSError) as exc:
        sys.exit(f"Could not finish the film: {exc}")
    print(f"{request['target']}  {int(seconds // 60)}:{seconds % 60:04.1f}")
