"""Create an editable CE project or render one trusted scene with evidence."""

import argparse
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
from datetime import datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
FILMS = {
    "paths": "PathsToTheMiddle",
    "mirror": "EllipticMirror",
    "sunflower": "SunflowerTurns",
    "tower": "StraightLines",
    "beats": "HearingBeats",
}


def project(dest, example="starter"):
    """Copy only known inputs. Never copy a cache, run scene code, or overlay a project."""
    root = Path(dest).expanduser().resolve()
    if root.exists():
        raise ValueError(f"Choose a new project directory. Already exists: {root}")
    starter = ASSETS / "starter"
    if not starter.is_dir():
        raise ValueError("Create projects from the installed skill's scripts/studio.py")
    if root.is_relative_to(HERE.parent):
        raise ValueError("Create your editable project outside the installed skill directory")
    sources = {starter / n: n for n in (".gitignore", "pyproject.toml", "manim.cfg")}
    if example in ("starter", "all"):
        for name in ("scenes.py", "typst_scene.py"):
            sources[starter / name] = name
    if example != "starter":
        films = ASSETS / "films"
        keys = list(FILMS) if example == "all" else [example]
        for name in ["film_tools.py"] + [n for k in keys for n in (k + ".py", FILMS[k] + ".json")]:
            sources[films / name] = name
    for name in ("studio.py", "inspect_video.py", "doctor.py", "narrate.py", "monster.py", "monster_dsp.py"):
        sources[HERE / name] = f"tools/{name}"
    for source in sources:
        if not source.is_file() or source.is_symlink():
            raise ValueError(f"Missing or invalid project asset: {source}")
    root.mkdir(exist_ok=False, parents=True)
    (root / "tools").mkdir()
    for source, target in sources.items():
        shutil.copyfile(source, root / target)
    options = ["scenes.py SecantToTangent"] if example in ("starter", "all") else []
    options.extend(f"{k}.py {v}" for k, v in FILMS.items() if example in (k, "all"))
    commands = "\n".join(f"uv run python tools/studio.py render {pair}" for pair in options)
    readme = (
        "# Editable Manim project\n\n"
        "Review the Python before running it. Run from this directory using Python 3.11+ and uv. "
        "The film examples use LaTeX and dvisvgm. The secant starter uses Pango alone.\n\n"
        "```sh\nuv sync\nuv run python tools/doctor.py\n" + commands + "\n```\n\n"
        "Add `--final` to a render command for a 1920 × 1080, 30 fps MP4. "
        "Each run gets a new directory in renders with the video, a command record and a review. "
        "Watch it, inspect the contact sheet and verify the difficult transitions. "
        "Keep uv.lock with the source. Use `uv sync --extra typst` for the optional Typst starter.\n"
    )
    if example != "starter":
        readme += (
            "\n## Voice and sound\n\nThe JSON beside each film is an editable timeline in seconds. "
            "Bracketed lines describe sounds. Each film synthesizes its own original sound cues. "
            "Add your synchronized mono 16-bit PCM recording at `voice/<SceneClass>.wav`, "
            "including any leading silence. The recording must fit the timeline. "
            "For the optional deep British bass narrator, run `uv run python tools/narrate.py <SceneClass>.json` "
            "before rendering. Use `--voice af_heart` for the earlier voice. Narration uses a separate Kokoro ONNX runtime and never replaces an existing take. "
            "Optional monster effects are applied to the voice before mixing. Use "
            "`uv run python tools/monster.py dry.wav --preset daemon --timed --out voice/<SceneClass>.wav` "
            "with a fresh destination. Choose daemon, iron, or possession. "
            "Set FILM_AUDIO=score for the sound cues alone or FILM_AUDIO=0 for silence. "
            "A sidecar SRT is exported separately. Keep the scene clock and script in sync when editing.\n"
        )
    (root / "README.md").write_text(readme, encoding="utf-8")
    print(f"Project created at {root}\nRun inside this directory after checking the source\n{commands}")
    return root


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def render(file, scene, *, final=False, out=None, cues=None):
    """Run the active interpreter, with no shell, and inspect the resulting MP4."""
    file = Path(file).expanduser().resolve()
    if file.suffix != ".py" or not file.is_file():
        raise ValueError(f"Expected a local Python file: {file}")
    source = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
    if not scene.isidentifier() or not any(
        isinstance(c, ast.ClassDef) and c.name == scene for c in source.body
    ):
        raise ValueError(f"Name a scene class defined in {file.name}. No class {scene!r} found.")
    # CE may silently fall back to the sole class after a name typo.
    workspace = file.parent
    if (HERE.parent / "SKILL.md").is_file() and workspace.is_relative_to(HERE.parent):
        raise ValueError("Copy the scene out of the installed skill before rendering")
    ce_version = version("manim")
    project_file = workspace / "pyproject.toml"
    if project_file.is_file():
        project_meta = tomllib.loads(project_file.read_text(encoding="utf-8")).get("project", {})
        for spec in project_meta.get("dependencies", []):
            if spec.startswith("manim==") and spec[7:] != ce_version:
                raise ValueError(
                    f"Project requests {spec}. Active CE is {ce_version}. Use the project's interpreter."
                )
    from inspect_video import inspect

    if cues is not None:
        cues = Path(cues).expanduser().resolve()
        if not cues.is_file():
            raise ValueError(f"No cue sheet at {cues}")
    elif (workspace / "film_tools.py").is_file() and (workspace / f"{scene}.json").is_file():
        cues = workspace / f"{scene}.json"
    kind = "final" if final else "preview"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder = (
        Path(out).expanduser().resolve()
        if out is not None
        else workspace / "renders" / f"{scene}-{kind}-{stamp}"
    )
    if (HERE.parent / "SKILL.md").is_file() and folder.is_relative_to(HERE.parent):
        raise ValueError("Choose an output directory outside the installed skill")
    if folder.exists():
        raise ValueError(f"Choose a fresh output directory. Already exists: {folder}")
    quality = (
        [
            "-r",
            "1920,1080",
            "--fps",
            "30",
            "--video-codec",
            "libx264",
            "--pixel-format",
            "yuv420p",
            "--encoder-option",
            "crf=16",
        ]
        if final
        else ["-ql"]
    )
    command = [
        sys.executable,
        "-m",
        "manim",
        "render",
        "--renderer",
        "cairo",
        "--silent",
        "--progress_bar",
        "none",
        "--format",
        "mp4",
        "--media_dir",
        str(folder / "media"),
        *quality,
        str(file),
        scene,
    ]
    folder.mkdir(parents=True, exist_ok=False)
    files = [
        file,
        project_file,
        workspace / "manim.cfg",
        workspace / "uv.lock",
        workspace / "film_tools.py",
        workspace / "voice" / f"{scene}.wav",
    ]
    if cues:
        files.append(cues)
    record = {
        "scene": scene,
        "quality": kind,
        "python": sys.version.split()[0],
        "manim": ce_version,
        "cwd": str(workspace),
        "command": command,
        "film_audio": os.getenv("FILM_AUDIO", "auto"),
        "inputs_sha256": {str(p): digest(p) for p in files if p.is_file()},
    }
    manifest = folder / "render.json"
    manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    log = folder / "render.log"
    print(f"Rendering {scene} with CE {ce_version}. Log at {log}", flush=True)
    with log.open("w", encoding="utf-8") as handle:
        proc = subprocess.run(command, cwd=workspace, stdout=handle, stderr=subprocess.STDOUT, check=False)
    if proc.returncode:
        raise ValueError(f"Render returned {proc.returncode}. Inspect {log}")
    movies = [
        p
        for p in (folder / "media").rglob(f"{scene}.mp4")
        if "partial_movie_files" not in p.parts and "sections" not in p.parts
    ]
    if len(movies) != 1:
        raise ValueError(f"Expected exactly one {scene}.mp4. Found {len(movies)}. Inspect {log}")
    movie = folder / movies[0].name
    shutil.copyfile(movies[0], movie)
    srt = movies[0].with_suffix(".srt")
    if srt.is_file():
        shutil.copyfile(srt, folder / srt.name)
    report = inspect(movie, folder / "review", count=12, cues=cues)
    if final and (
        (report["width"], report["height"]) != (1920, 1080)
        or abs((report["nominal_fps"] or 0) - 30) > 0.02
        or report["codec"] != "h264"
    ):
        raise ValueError("Unexpected final dimensions, fps or codec. Inspect the render and config.")
    record["movie_sha256"] = digest(movie)
    record["movie"] = str(movie)
    record["review"] = str(folder / "review" / "inspection.json")
    manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(
        f"{movie}\n{report['decoded_frames']} decoded frames · "
        f"{report['duration_estimate_seconds']:.2f} s\n{folder / 'review' / 'contact-sheet.jpg'}"
    )
    for item in report["notes"]:
        print(f"Review · {item}")
    return movie


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    new = commands.add_parser("new", help="Copy a starter or a full example into a new directory")
    new.add_argument("dest", type=Path)
    new.add_argument("--example", choices=["starter", *FILMS, "all"], default="starter")
    movie = commands.add_parser("render", help="Run one reviewed local CE class and inspect its video")
    movie.add_argument("file", type=Path)
    movie.add_argument("scene")
    movie.add_argument("--final", action="store_true", help="Render 1080p30 instead of 480p15")
    movie.add_argument(
        "--out", type=Path, help="New run directory, default is a unique directory in renders/"
    )
    movie.add_argument("--cues", type=Path, help="Optional timeline JSON for targeted review")
    args = parser.parse_args()
    try:
        if args.action == "new":
            project(args.dest, args.example)
        else:
            render(args.file, args.scene, final=args.final, out=args.out, cues=args.cues)
    except (ValueError, OSError, SyntaxError, ImportError, PackageNotFoundError) as exc:
        parser.exit(1, f"Studio failed: {exc}\n")


if __name__ == "__main__":
    main()
