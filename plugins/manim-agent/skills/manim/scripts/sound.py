"""The last layer. It reads what is said, when each word falls and what the picture did, and only then adds music.

sound.toml holds its decisions: which moments get music, which way it goes, and why. The picture
is never rendered again for it, so changing the music takes seconds.
"""

import hashlib
import json
import sys
import tomllib
import wave
from fractions import Fraction
from pathlib import Path

import av
import jazz_piano
import numpy as np

RATE = 48_000
HEAD = """# Layer 4, decided last. Which moments deserve music, how they feel, which way they go, and why.
#   at     the moment: a line of the script plus seconds, copied from the list that `manim-agent sound` prints
#   why    what the viewer should feel happen here, in your own words. If nothing comes to mind, delete the moment
#   feel   "tense" is minor and dissonant, "bright" is major and higher, "open" hangs unresolved, "plain" is none of these
#   way    "down" as when something shrinks or fails, "up" as when it grows or speeds up, "circle" goes round and comes home, "steady"
#   chords your own progression when none of that fits, such as "E.m9 Eb.9#11 D.maj9"
# The largest events not listed here fill in quietly and keep the last feeling, up to accompaniment_density. fill = 0 stops that in a scene.
"""


def load_wav(path):
    with wave.open(str(path), "rb") as src:
        channels, rate = src.getnchannels(), src.getframerate()
        if channels not in (1, 2) or src.getsampwidth() != 2:
            raise ValueError("Supply a mono or stereo 16-bit PCM WAV")
        return np.frombuffer(src.readframes(src.getnframes()), "<i2").reshape(-1, channels) / 32768, rate


def recording(root, scene):
    """The user's own take comes before the generated one."""
    return next((p for p in (root / "voice" / f"{scene}.wav", root / ".work/voice" / f"{scene}.wav") if p.is_file()), None)


def sheet(cues, picture):
    """What the sound layer has to choose from: every event, when it falls in the script, and the words around it."""
    starts, out = list(cues["keys"].items()), []
    words = [w for key in cues["keys"] for w in cues.get("words", {}).get(key, [])]
    for g in jazz_piano.gestures(picture["events"]):
        a, b = min(e["start"] for e in g["items"]), max(e["end"] for e in g["items"])
        key, (begin, _) = next(((k, span) for k, span in reversed(starts) if span[0] - 1.2 <= a), starts[0])
        said = " ".join(w for w, x, y in words if y > a - 0.4 and x < b + 0.4)
        labels = " / ".join(dict.fromkeys(e["what"] for e in picture["events"] if e["play"] == g["play"] and e.get("what")))
        out.append({"at": f"{key}{a - begin:+.1f}", "start": a, "end": b, "kind": g["saw"], "way": g["way"], "size": g["size"], "count": len(g["items"]),
                    "play": g["play"], "said": said, "shows": next((e["shows"] for e in picture["events"] if e["play"] == g["play"] and e.get("shows")), ""), "labels": labels[:50], "sense": cues.get("senses", {}).get(key, "")})  # fmt: skip
    return out


def printed(scene, rows):
    lines = [f"\n{scene}", f"  {'at':14} {'seconds':>12}  {'what':12} {'way':7} size  while it says"]
    told = None
    for r in rows:
        if r["sense"] and r["sense"] != told:
            lines.append(f"  — {r['sense']}")
        told = r["sense"]
        size = "●●●" if r["size"] > 0.3 else "●●" if r["size"] > 0.05 else "●" if r["size"] > 0.005 else "·"
        many = f"{r['kind']} ×{r['count']}" if r["count"] > 1 else r["kind"]
        note = f"  = {r['shows']}" if r["shows"] else f"  [{r['labels']}]" if r["labels"] else ""
        words = r["said"][:70] or "(pause)"
        lines.append(f"  {r['at']:14} {r['start']:5.1f}–{r['end']:5.1f}  {many:12} {r['way']:7} {size:4}  {words}{note}")
    return "\n".join(lines)


def draft(scenes):
    """A first sound.toml: the largest event every ten seconds or so, with every reason still to be written."""
    out = [HEAD]
    for scene, cues, picture in scenes:
        rows = {r["play"]: r for r in sheet(cues, picture)}
        picked = jazz_piano.moments(picture["events"], cues["duration"], picture["curtain"], 0.2)
        out += [f"[{scene}]", "moments = ["]
        for g in picked:
            r = rows[g["play"]]
            out.append(f'  {{ at = "{r["at"]}", feel = "plain", way = "{g["way"]}", why = "" }},  # {r["kind"]}: {r["shows"] or r["said"][:60]}'.replace("\n", " "))
        out += ["]", ""]
    return "\n".join(out)


def choose(scene, cues, picture, plan):
    """Attach the decisions of sound.toml to the events they are about."""
    picks, events = plan.get(scene, {}), [dict(e) for e in picture["events"]]
    rows, problems, feels = sheet(cues, picture), [], []
    for m in picks.get("moments", []):
        key, sign, seconds = m.get("at", "").rpartition("+") if "+" in m.get("at", "") else m.get("at", "").rpartition("-")
        name = f"{scene}: {m.get('at')}"
        try:
            when = cues["keys"][key][0] + float(sign + seconds)
        except (KeyError, ValueError):
            problems.append(f"{name} is not a line of this scene plus seconds, such as {rows[0]['at'] if rows else 'key+1.0'}")
            continue
        near = min(rows, key=lambda r: abs(r["start"] - when), default=None)
        if near is None or abs(near["start"] - when) > 0.8:
            problems.append(f"{name}: nothing happens in the picture there. Look at the list again")
            continue
        way, feel, chords = m.get("way", near["way"]), m.get("feel", "plain"), m.get("chords", "").split()
        if way not in jazz_piano.WAYS or feel not in jazz_piano.FEELS:
            problems.append(f"{name}: way can be {', '.join(jazz_piano.WAYS)}. feel can be {', '.join(jazz_piano.FEELS)}. For anything else, write chords")
            continue
        unknown = [c for c in chords if c.partition(".")[0] not in jazz_piano.ROOTS or c.partition(".")[2] not in jazz_piano.SHAPES]
        if unknown:
            problems.append(f"{name}: cannot play {', '.join(unknown)}. A chord is a root and a shape: {', '.join(jazz_piano.ROOTS)}, then {', '.join(jazz_piano.SHAPES)}")
            continue
        feels.append((near["start"], feel))
        if not str(m.get("why", "")).strip():
            problems.append(f"{name} has no reason yet. Write why it deserves music, or delete it")
        for e in events:
            if e["play"] == near["play"]:
                e["chord"], e["feel"], e["chords"] = way, feel, chords
    for a, b, text in cues["lines"]:  # a question hangs until it is over, unless something else was decided there
        if text.rstrip(" \"'”’)").endswith("?") and not any(a <= t <= b for t, _ in feels):
            feels += [(a, "open"), (b + 0.6, next((f for t, f in sorted(feels, reverse=True) if t < a), "plain"))]
    return events, feels, problems


def compose(root, folder, scene, settings, plan, order=0, last=True):
    """Voice, the scene's own sounds and the piano, as stereo samples. plan is None before the sound layer exists."""
    cues, picture = json.loads((root / f"{scene}.json").read_text(encoding="utf-8")), json.loads((folder / "picture.json").read_text())
    sound, problems = settings["sound"], []
    out = np.zeros((round(cues["duration"] * RATE), 2))
    voice, rate, take = None, RATE, recording(root, scene)
    if take is not None and settings["voice"]["engine"] != "none":
        pcm, rate = load_wav(take)
        if len(pcm) / rate > cues["duration"] + 0.01:
            raise ValueError(f"{scene}: the recording is longer than the scene. Retime the film")
        t = np.arange(min(round(len(pcm) * RATE / rate), len(out))) * rate / RATE
        for side in range(2):
            out[: len(t), side] += np.interp(t, np.arange(len(pcm)), pcm[:, min(side, pcm.shape[1] - 1)])
        voice = pcm.mean(axis=1)
    if (folder / "own.npy").is_file() and sound["music"] != "none":
        out += np.load(folder / "own.npy")[: len(out)] * (sound["under_voice"] if voice is not None else 1)
    if plan is not None and "none" not in (sound["music"], sound["accompaniment"]):
        events, feels, problems = choose(scene, cues, picture, plan)
        piano = jazz_piano.accompany(
            events, cues["duration"], scene, lines=cues["lines"], last=last, busy=picture["own"], rests=plan.get(scene, {}).get("rests", []), curtain=picture["curtain"],
            order=order, feels=feels, density=plan.get(scene, {}).get("fill", sound["accompaniment_density"]),
            voice=voice, voice_rate=rate, level=sound["accompaniment_level"], dip=sound["accompaniment_dip"],
        )  # fmt: skip
        out = out if piano is None else out + piano
    fade = round(0.1 * RATE)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    peak = np.abs(out).max()
    return out * min(1.0, 0.8 / peak) if peak else out, problems


def write(movie, samples, target):
    """The picture copied untouched, with this sound."""
    target = Path(target)
    with wave.open(str(target.with_name("mix.wav")), "wb") as f:
        f.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(np.rint(samples * 32767).astype("<i2").tobytes())
    partial = target.with_name(f".{target.name}")
    with av.open(str(movie)) as src, av.open(str(partial), "w", format="mp4", options={"movflags": "+faststart"}) as out:
        stream = src.streams.video[0]
        video, voice = out.add_stream_from_template(stream), out.add_stream("aac", rate=RATE, layout="stereo")
        voice.bit_rate, packets = 192_000, []
        for packet in src.demux(stream):
            if packet.dts is not None:
                packets.append((float(packet.dts * packet.time_base), packet))
                packet.stream = video
        audio = samples.T.astype(np.float32)
        for i in range(0, audio.shape[1], 1024):
            frame = av.AudioFrame.from_ndarray(np.ascontiguousarray(audio[:, i : i + 1024]), format="fltp", layout="stereo")
            frame.sample_rate, frame.pts, frame.time_base = RATE, i, Fraction(1, RATE)
            packets += [(i / RATE, p) for p in voice.encode(frame)]
        packets += [(audio.shape[1] / RATE, p) for p in voice.encode(None)]
        for _, packet in sorted(packets, key=lambda x: x[0]):
            out.mux(packet)
    partial.replace(target)


def stamp(root, folder, scene, settings):
    """Everything this layer depends on, so that it is redone when a layer below it, or a decision, has changed."""
    digest, take = hashlib.sha256(), recording(root, scene)
    here = Path(__file__).parent
    for path in (folder / "picture.json", folder / "own.npy", root / f"{scene}.json", root / "sound.toml", take, here / "jazz_piano.py", here / "sound.py"):
        digest.update(path.read_bytes() if path and path.is_file() else b"-")
    digest.update(json.dumps([settings["sound"], settings["voice"]["engine"]], sort_keys=True).encode())
    return digest.hexdigest()


def read_plan(root):
    path = root / "sound.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def mix(root, folder, scene, scenes, settings):
    """Bring one rendered scene's sound up to date. Returns what still needs a decision."""
    plan = read_plan(root)
    samples, problems = compose(root, folder, scene, settings, plan, scenes.index(scene) if scene in scenes else 0, scene == scenes[-1])
    write(folder / "picture.mp4", samples, folder / f"{scene}.mp4")
    (folder / "sound.json").write_text(json.dumps({"stamp": stamp(root, folder, scene, settings), "layer": plan is not None}))
    return problems


def main(request):
    root, settings, scenes = Path(request["project"]), request["settings"], request["scenes"]
    folders = [(s, root / ".work" / request["kind"] / s) for s in scenes]
    layered = [(s, f) for s, f in folders if (f / "picture.json").is_file()]
    if not layered:
        print("These scenes carry their own sound, so there is no separate sound layer.")
        return
    material = [(s, json.loads((root / f"{s}.json").read_text(encoding="utf-8")), json.loads((f / "picture.json").read_text())) for s, f in layered]
    plan, fresh = read_plan(root), False
    if plan is None:
        (root / "sound.toml").write_text(draft(material), encoding="utf-8")
        fresh = True
    else:
        odd = set(plan) - set(scenes)
        if odd:
            raise ValueError(f"sound.toml has {', '.join(sorted(odd))}, which film.toml does not. Scenes: {', '.join(scenes)}")
    if fresh or request["list"]:
        for scene, cues, picture in material:
            print(printed(scene, sheet(cues, picture)))
    notes = [n for s, f in layered for n in mix(root, f, s, scenes, settings)]
    if fresh:
        print(f"\nWrote {root / 'sound.toml'} with the largest events. That is a guess from size alone. Decide what each moment means, then run this again.")
    else:
        for s, f in layered:
            print(f"{s}  {f / (s + '.mp4')}")
        for n in notes:
            print(f"  decide  {n}")


if __name__ == "__main__":
    try:
        main(json.loads(sys.stdin.read()))
    except (ValueError, OSError, tomllib.TOMLDecodeError) as exc:
        sys.exit(f"Sound failed: {exc}")
