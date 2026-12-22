"""Create an editable film project, and render one scene of it with evidence."""

import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
from importlib.metadata import version
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
FILMS = {
    "paths": ("Five places, sixteen paths", ["PathsToTheMiddle"]),
    "mirror": ("The elliptic mirror", ["EllipticMirror"]),
    "sunflower": ("Sunflower turns", ["SunflowerTurns"]),
    "tower": ("Straight lines, curved tower", ["StraightLines"]),
    "beats": ("Hearing beats", ["HearingBeats"]),
    "starter": ("Secant to tangent", ["SecantToTangent"]),
}
FOLDERS = {"narrated": ASSETS / "template", "ai-native-sdlc": ASSETS / "films/ai-native-sdlc"}
EXAMPLES = (*FOLDERS, *FILMS)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def recorded_mode(example):
    """The mode an example film was made in. Hand-timed ones have none."""
    path = FOLDERS.get(example, ASSETS) / "film.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")).get("mode") if path.is_file() else None


def project(dest, example="narrated", title=None, mode=None):
    """Copy known sources only. Never overlay an existing folder or run what was copied."""
    root = Path(dest).expanduser().resolve()
    if root.exists():
        raise ValueError(f"Choose a new name. Already exists: {root}")
    if root.is_relative_to(ASSETS.parent):
        raise ValueError("Create projects outside the installed skill")
    if example in FOLDERS:
        sources = {p: p.name for p in FOLDERS[example].iterdir() if p.is_file() and p.name != ".DS_Store"}
    else:
        name, scenes = FILMS[example]
        source = ASSETS / ("starter/scenes.py" if example == "starter" else f"films/{example}.py")
        sources = {source: source.name}
        sources |= {ASSETS / f"films/{s}.json": f"{s}.json" for s in scenes if example != "starter"}
    sources[ASSETS / "films/film_tools.py"] = "film_tools.py"
    root.mkdir(parents=True)
    for source, target in sources.items():
        shutil.copyfile(source, root / target)
    film = root / "film.toml"
    if not film.is_file():
        film.write_text(
            f"title = {json.dumps(name)}\nfile = {json.dumps(source_name(example))}\nscenes = {json.dumps(scenes)}\n",
            encoding="utf-8",
        )
    if mode:
        head, *rest = [x for x in film.read_text(encoding="utf-8").splitlines() if not x.startswith("mode =")]
        film.write_text("\n".join([head, f'mode = "{mode}"', *rest]) + "\n", encoding="utf-8")
    if title:
        lines = film.read_text(encoding="utf-8").splitlines()
        lines = [f"title = {json.dumps(title, ensure_ascii=False)}" if x.startswith("title =") else x for x in lines]
        film.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return root


def source_name(example):
    return "scenes.py" if example == "starter" else f"{example}.py"


def layered(root, scene):
    """Whether the scene is drawn to a cue sheet with keys, which means its sound is a layer of its own."""
    cues = root / f"{scene}.json"
    return cues.is_file() and "keys" in json.loads(cues.read_text(encoding="utf-8"))


def inputs(root, file, scene):
    """Everything that can change a scene's picture. For a hand-timed film that includes its sound."""
    recording = root / "voice" / f"{scene}.wav"
    if not recording.is_file():
        recording = root / ".work/voice" / f"{scene}.wav"
    files = [*sorted(root.glob("*.py")), file, root / f"{scene}.json", root / "manim.cfg", *([] if layered(root, scene) else [recording])]
    out = {str(p.relative_to(root)): digest(p) for p in dict.fromkeys(files) if p.is_file()}
    if layered(root, scene):  # a note about meaning does not change what was drawn
        cues = json.loads((root / f"{scene}.json").read_text(encoding="utf-8"))
        timing = json.dumps([cues.get(k) for k in ("duration", "lines", "keys", "words")])
        out[f"{scene}.json"] = hashlib.sha256(timing.encode()).hexdigest()
    return out


def fingerprint(root, file, scene, settings):
    relevant = {k: settings[k] for k in ("render", "style", "palette", "sound")}
    relevant["render"] = {k: v for k, v in relevant["render"].items() if k != "jobs"}
    if layered(root, scene):
        del relevant["sound"]
    else:
        relevant["silent"] = settings["voice"]["engine"] == "none"
    return {"inputs": inputs(root, file, scene), "settings": relevant}


def command_for(file, scene, media, settings, final):
    r = settings["render"]
    quality = (
        ["-r", f"{r['width']},{r['height']}", "--fps", str(r["fps"]), "--video-codec", "libx264",
         "--pixel-format", "yuv420p", "--encoder-option", f"crf={r['crf']}"]
        if final
        else ["-ql"]
    )  # fmt: skip
    return [
        sys.executable, "-B", str(Path(__file__).with_name("manim_video.py")), "render", "--renderer", "cairo", "--silent", "--progress_bar", "none",
        "--format", "mp4", "--media_dir", str(media), *quality, str(file), scene,
    ]  # fmt: skip


def render(file, scene, folder, settings, *, final=False, environment=None, scenes=()):
    """Replace this scene's previous result. Keep the movie and its review, drop Manim's working files."""
    file, folder = Path(file).resolve(), Path(folder).resolve()
    root = file.parent
    if file.suffix != ".py" or not file.is_file():
        raise ValueError(f"No scene file at {file}")
    tree = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
    # CE may silently fall back to the only class after a typo.
    if not scene.isidentifier() or not any(isinstance(c, ast.ClassDef) and c.name == scene for c in tree.body):
        raise ValueError(f"No class {scene!r} in {file.name}")
    if ".work" not in folder.parts:
        raise ValueError("Renders belong in the project's .work folder")
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    media, log = folder / "media", folder / "render.log"
    command = command_for(file, scene, media, settings, final)
    record = {"scene": scene, "final": final, "manim": version("manim"), "command": command,
              **fingerprint(root, file, scene, settings)}  # fmt: skip
    environment = {**(environment or os.environ), "MANIM_AGENT_PICTURE": str(folder / "picture.json")}
    with log.open("w", encoding="utf-8") as handle:
        code = subprocess.run(command, cwd=root, env=environment, stdout=handle, stderr=subprocess.STDOUT, check=False).returncode
    if code:
        raise ValueError(f"{scene} did not render. The end of {log}:\n" + "\n".join(log.read_text().splitlines()[-25:]))
    movies = [p for p in media.rglob(f"{scene}.mp4") if not {"partial_movie_files", "sections"} & set(p.parts)]
    if len(movies) != 1:
        raise ValueError(f"Expected one {scene}.mp4, found {len(movies)}. See {log}")
    movie = folder / f"{scene}.mp4"
    picture = (folder / "picture.json").is_file()
    movies[0].replace(folder / "picture.mp4" if picture else movie)
    shutil.rmtree(media)
    if picture:  # the voice, and the sound layer if it has been decided
        import sound

        sound.mix(root, folder, scene, list(scenes) or [scene], settings)
    from inspect_video import inspect

    cues = root / f"{scene}.json"
    report = inspect(movie, folder / "review", count=None, cues=cues if cues.is_file() else None)
    if report["colour_matrix"] != "bt709":
        raise ValueError(f"{scene} was encoded without the BT.709 colour matrix, so players would shift its colours.")
    r = settings["render"]
    if final and (report["width"], report["height"], report["codec"]) != (r["width"], r["height"], "h264"):
        raise ValueError(f"{scene} came out as {report['width']}x{report['height']} {report['codec']}. Check manim.cfg.")
    (folder / "render.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return movie, report


if __name__ == "__main__":
    request = json.loads(sys.stdin.read())
    try:
        movie, report = render(
            request["file"], request["scene"], request["folder"], request["settings"], final=request["final"], scenes=request["scenes"],
            environment={**os.environ, "MANIM_AGENT_SETTINGS": json.dumps(request["settings"])},
        )  # fmt: skip
    except (ValueError, OSError, SyntaxError) as exc:
        sys.exit(str(exc))
    late = [x for x in (movie.parent / "render.log").read_text().splitlines() if x.startswith("LATE")]
    print(f"{request['scene']}  {report['duration_estimate_seconds']:.1f} s\n  video  {movie}\n  sheet  {movie.parent / 'review/contact-sheet.jpg'}")
    for note in [*report["notes"], *late]:
        print(f"  check  {note}")
