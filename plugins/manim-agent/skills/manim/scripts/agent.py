"""manim-agent: set up, write, render, finish and clean up Manim films.

Drafts stay in ~/.manim-agent/projects/NAME/.work and are replaced on every render.
Only finished films reach the output folder.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if sys.version_info < (3, 11):  # noqa: UP036 - run directly, this may meet an older system Python
    sys.exit("Run this with Python 3.11 or newer, for example: uv run --no-project --python 3.12 " + sys.argv[0] + " setup")

import fidelity
import settings as config
import setup_runtime
import source
import studio

HERE = Path(__file__).resolve().parent


def locate(name):
    """A project name, a path, or the current folder."""
    here = Path(name).expanduser() if name else Path.cwd()
    for path in (config.home() / "projects" / name, here) if name else (here,):
        if (path / "film.toml").is_file():
            return path.resolve()
    raise ValueError(f"No film called {name}. List them with: manim-agent status" if name else "Name a project, or run this inside one.")


def film(root):
    data = config.read(root / "film.toml")
    title, file, scenes = data.get("title"), data.get("file"), data.get("scenes")
    if not (isinstance(title, str) and isinstance(file, str) and isinstance(scenes, list) and scenes):
        raise ValueError(f"{root / 'film.toml'} needs a title, a file and a list of scenes")
    return title, root / file, scenes


def tool(environment, script, request, **kwargs):
    interpreter = config.python(environment)
    if not interpreter.is_file():
        raise ValueError(f"The {environment} environment is not installed. Run: manim-agent setup")
    env = {**os.environ, "MANIM_AGENT_HOME": str(config.home()), "PYTHONWARNINGS": "ignore", "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([str(interpreter), "-B", str(HERE / script)], input=json.dumps(request), text=True, env=env, check=False, **kwargs)


def size(path):
    return sum(p.lstat().st_size for p in path.rglob("*") if not p.is_dir()) if path.is_dir() else 0


def human(n):
    return f"{n / 1e9:.1f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


def cmd_new(args):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.name):
        raise ValueError("Use letters, digits, dots and dashes in a project name")
    if args.mode is None and args.source:
        raise ValueError("Say how to use the source. --mode faithful animates it as it stands, --mode melting-pot draws a new argument from it")
    if args.mode == "faithful" and (len(args.source) != 1 or args.example != "narrated"):
        raise ValueError("A faithful film is made from exactly one --source, a link or a file")
    if args.section and args.mode != "faithful":
        raise ValueError("--section goes with --mode faithful")
    folder = Path(args.at).expanduser() if args.at else config.home() / "projects"
    mode = args.mode or studio.recorded_mode(args.example) or "melting-pot"
    if mode != "faithful":
        root = studio.project(folder / args.name, args.example, args.title, mode)
        print(root)
        for origin in args.source:
            add_source(root, origin)
        return
    root = studio.project(folder / args.name, args.example, args.title, mode)
    try:
        data, problems = source.capture(args.source[0], root / "sources/a", args.section)
        scenes, script, code, visuals = fidelity.draft(data)
    except BaseException:
        shutil.rmtree(root)  # nothing in it yet but copies of the template
        raise
    (root / "script.toml").write_text(script, encoding="utf-8")
    (root / "film.py").write_text(code, encoding="utf-8")
    (root / "visuals.toml").write_text(visuals, encoding="utf-8")
    title = args.title or data["section"] or data["title"]
    (root / "film.toml").write_text(
        f'title = {json.dumps(title, ensure_ascii=False)}\nfile = "film.py"\nmode = "faithful"\nscenes = {json.dumps(scenes)}\n', encoding="utf-8")
    print(root)
    captured(root / "sources/a", data, problems)
    print(f"About {data['words'] / voice_pace():.0f} minutes read in full. If that is long, ask the user before leaving anything out.")


def voice_pace():
    """Words a minute with pauses, as measured for the default narrator."""
    return 130


def captured(folder, data, problems):
    kinds = [b["kind"] for b in data["blocks"]]
    print(f"{folder / 'source.md'}\n{data['words']} words. " + ", ".join(f"{kinds.count(k)} {k}" for k in dict.fromkeys(kinds)))
    if data.get("text_skipped"):
        print("Read as page furniture, check that none of it is content: " + "; ".join(data["text_skipped"])[:400])
    for note in problems:
        print(f"  check  {note}")


def add_source(root, origin):
    taken = {p.name for p in (root / "sources").glob("*")}
    name = next(n for n in "abcdefghijklmnopqrstuvwxyz" if n not in taken)
    data, problems = source.capture(origin, root / "sources" / name)
    plan = root / "sources.toml"
    if not plan.is_file():
        shutil.copyfile(studio.ASSETS / "sources.toml", plan)
    with plan.open("a", encoding="utf-8") as out:
        out.write(f'\n[[source]]\nid = "{name}"\ntitle = {json.dumps(data["title"], ensure_ascii=False)}\nurl = {json.dumps(data["origin"], ensure_ascii=False)}\n')
    captured(root / "sources" / name, data, problems)


def cmd_capture(args):
    root = locate(args.project)
    if fidelity.mode_of(config.read(root / "film.toml")) == "faithful":
        raise ValueError("A faithful film has one source, captured by: manim-agent new NAME --mode faithful --source URL-or-file")
    for origin in args.source:
        add_source(root, origin)


def cmd_look(args):
    root = locate(args.project)
    folders = sorted(p.parent for p in (root / "sources").glob("*/source.json"))
    if not folders:
        raise ValueError(f"{root.name} has no captured source")
    return max(tool("render", "look.py", {"folder": str(folder)}).returncode for folder in folders)


def cmd_check(args):
    problems = compare(locate(args.project))
    return bool(problems)


def compare(root):
    _, problems, notes = fidelity.check(root)
    for note in notes:
        print(f"  judge  {note}")
    for problem in problems:
        print(f"  FIX    {problem}")
    print("Nothing to fix. The check compares words, order and labels. Whether a picture means the same is for you to judge."
          if not problems else f"{len(problems)} to fix.")  # fmt: skip
    return problems


def must_match(root):
    """A film that claims to follow its sources does not get a final render, or leave, until it does."""
    if fidelity.mode_of(config.read(root / "film.toml")) and compare(root):
        raise ValueError(f"The film and its sources disagree. Fix the list above, then run: manim-agent check {root.name}")


def voice_stamp(root, options):
    return hashlib.sha256((root / "script.toml").read_bytes() + json.dumps(options["voice"]).encode()).hexdigest()


def narrate(root, options):
    if not (root / "script.toml").is_file():
        raise ValueError(f"{root} has no script.toml. Its cue sheets are the scene JSON files.")
    where = "voice" if options["voice"]["engine"] == "kokoro" else "render"
    code = tool(where, "voice.py", {"project": str(root), "settings": options, "models": str(config.home() / "voice")}).returncode
    if not code:
        (root / ".work/voice/stamp").write_text(voice_stamp(root, options))
    return code


def cmd_voice(args):
    root = locate(args.project)
    return narrate(root, config.load(root))


def cmd_render(args):
    root = locate(args.project)
    options = config.load(root)
    _, file, scenes = film(root)
    unknown = set(args.scenes) - set(scenes)
    if unknown:
        raise ValueError(f"Not in film.toml: {', '.join(sorted(unknown))}. Scenes: {', '.join(scenes)}")
    if args.final:
        must_match(root)
    if (root / "script.toml").is_file():
        stamp = root / ".work/voice/stamp"
        if not stamp.is_file() or stamp.read_text() != voice_stamp(root, options):
            print("The script or voice changed, so reading it first.", flush=True)
            if narrate(root, options):
                return 1
    kind = "final" if args.final else "draft"
    jobs = args.jobs or options["render"]["jobs"] or max(1, (os.cpu_count() or 2) // 2)

    def one(scene):
        request = {"file": str(file), "scene": scene, "folder": str(root / ".work" / kind / scene), "settings": options, "final": args.final}
        result = tool("render", "studio.py", request, capture_output=True)
        print(result.stdout + (f"FAILED {scene}\n{result.stderr}" if result.returncode else ""), end="", flush=True)
        return result.returncode

    with ThreadPoolExecutor(jobs) as pool:
        return max(pool.map(one, args.scenes or scenes))


def cmd_finish(args):
    root = locate(args.project)
    options = config.load(root)
    title, file, scenes = film(root)
    must_match(root)
    movies = []
    for scene in scenes:
        folder = root / ".work/final" / scene
        record = folder / "render.json"
        if not record.is_file():
            raise ValueError(f"{scene} has no final render. Run: manim-agent render {root.name} --final")
        made = json.loads(record.read_text(encoding="utf-8"))
        now = studio.fingerprint(root, file, scene, options)
        if any(made[k] != now[k] for k in now):
            raise ValueError(f"{scene} changed after its final render. Run: manim-agent render {root.name} --final {scene}")
        movies.append(str(folder / f"{scene}.mp4"))
    out = Path(options["output"]["folder"])
    out.mkdir(parents=True, exist_ok=True)
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", title).strip(" .") or root.name
    target, n = out / f"{name}.mp4", 2
    while target.exists() and not args.replace:
        target, n = out / f"{name} ({n}).mp4", n + 1
    request = {"movies": movies, "sheets": [str(root / f"{s}.json") for s in scenes], "target": str(target), "loudness": options["sound"]["loudness"]}
    code = tool("render", "finish.py", request).returncode
    if not code and not args.keep_work:
        freed = size(root / ".work")
        shutil.rmtree(root / ".work")
        print(f"Cleared {human(freed)} of drafts. The source is in {root}")
    return code


def works():
    return sorted((config.home() / "projects").glob("*/.work"))


def cmd_clean(args):
    folders = [locate(args.project) / ".work"] if args.project else works()
    total = 0
    for folder in folders:
        if folder.is_dir():
            total += size(folder)
            print(f"{'Would clear' if args.dry_run else 'Cleared'} {folder}  {human(size(folder))}")
            if not args.dry_run:
                shutil.rmtree(folder)
    print(f"{human(total)} in all. Sources and finished films are untouched.")


def cmd_status(args):
    root = config.home()
    print(f"{root}  (version {setup_runtime.version()})")
    for name in ("render", "voice", "effects"):
        print(f"  {name:8} {human(size(root / name)) if config.python(name).is_file() else 'not installed'}")
    out = Path(config.load()["output"]["folder"])
    print(f"Finished films: {out}")
    for path in sorted((root / "projects").glob("*/film.toml")):
        drafts = size(path.parent / ".work")
        print(f"  {path.parent.name}" + (f"  ({human(drafts)} of drafts)" if drafts else ""))


def cmd_doctor(args):
    root, problems = config.home(), []
    if not config.python("render").is_file():
        raise ValueError("Not set up yet. Run: manim-agent setup")
    options = config.load()
    print(f"version    {setup_runtime.version()}\nhome       {root}\nfilms      {options['output']['folder']}")
    report = setup_runtime.check_render()
    print(f"manim      {report['manim']} {'rendered a test scene' if not report['scene'] else 'cannot render'}")
    if report["scene"]:
        problems.append("Manim cannot render. Run manim-agent setup again. The error was:\n" + report["scene"])
    latex = "yes" if shutil.which("latex") else "no (MathTex and Tex need it, MathTypst and plain text do not)"
    print(f"latex      {'broken' if report['latex'] else latex}")
    if report["latex"]:
        problems.append(report["latex"])
    engine = options["voice"]["engine"]
    ready = engine == "none"
    if engine == "command":
        ready = bool(shutil.which(options["voice"]["command"][0]))
    if engine == "kokoro":
        ready = config.python("voice").is_file() and all((root / "voice" / n).is_file() for n in setup_runtime.MODELS)
    print(f"voice      {engine} {options['voice']['name'] if engine == 'kokoro' else ''} {'ready' if ready else 'missing'}")
    if not ready:
        problems.append("The configured voice is not available. Run manim-agent setup, or change [voice] in config.toml.")
    for name in ("render", "voice"):
        if config.python(name).is_file() and not setup_runtime.env_ready(name):
            problems.append(f"The {name} environment is out of date. Run: manim-agent setup")
    print("\n".join(problems) or "Everything works.")
    return bool(problems)


def cmd_config(args):
    if args.path:
        print(config.home() / "config.toml")
    else:
        print(json.dumps(config.load(locate(args.project) if args.project else None), indent=2, ensure_ascii=False))


def cmd_setup(args):
    clients = None if args.client is None else [c for c in args.client if c != "none"]
    setup_runtime.setup(yes=args.yes, dry_run=args.dry_run, voice=not args.no_voice, effects=args.effects,
                        clients=clients, source=args.source, link=not args.no_link)  # fmt: skip


def cmd_uninstall(args):
    setup_runtime.uninstall(everything=args.everything)


def parser():
    top = argparse.ArgumentParser(prog="manim-agent", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    top.add_argument("--version", action="version", version=setup_runtime.version())
    commands = top.add_subparsers(dest="command", required=True)

    def add(name, function, text):
        p = commands.add_parser(name, help=text, description=text)
        p.set_defaults(run=function)
        return p

    p = add("setup", cmd_setup, "Install or update the private runtime. Shows a plan first.")
    p.add_argument("--yes", action="store_true", help="Accept the plan")
    p.add_argument("--dry-run", action="store_true", help="Only show the plan")
    p.add_argument("--no-voice", action="store_true", help="Skip the local narrator (about 600 MB)")
    p.add_argument("--effects", action="store_true", help="Add the optional voice effects")
    p.add_argument("--client", action="append", choices=("claude", "codex", "none"), help="Register only here. Default: every one found")
    p.add_argument("--source", default=setup_runtime.REPOSITORY, help="Plugin source: a GitHub repository or a local checkout")
    p.add_argument("--no-link", action="store_true", help="Do not link the command into ~/.local/bin")
    p = add("new", cmd_new, "Start a film.")
    p.add_argument("name")
    p.add_argument("--example", choices=studio.EXAMPLES, default="narrated", help="What to start from (default: narrated)")
    p.add_argument("--mode", choices=fidelity.MODES, help="faithful: animate one piece exactly as it is. melting-pot: one argument from many sources or a topic (default)")
    p.add_argument("--source", action="append", default=[], help="A link, or an HTML, Markdown or text file. Repeat it for a melting pot")
    p.add_argument("--section", help="faithful: only the part under this heading")
    p.add_argument("--title", help="Also the finished file's name")
    p.add_argument("--at", help="Parent folder. Default: ~/.manim-agent/projects")
    p = add("capture", cmd_capture, "Add sources to a melting-pot film.")
    p.add_argument("project")
    p.add_argument("source", nargs="+", help="A link, or an HTML, Markdown or text file")
    p = add("look", cmd_look, "Turn a source's images and animations into pictures to open.")
    p.add_argument("project", nargs="?")
    p = add("check", cmd_check, "Compare a film with its sources: omissions, additions, order, visuals, claims.")
    p.add_argument("project", nargs="?")
    p = add("voice", cmd_voice, "Read script.toml, measure it and write the cue sheets.")
    p.add_argument("project", nargs="?")
    p = add("render", cmd_render, "Render scenes side by side. Drafts are 480p.")
    p.add_argument("project")
    p.add_argument("scenes", nargs="*")
    p.add_argument("--final", action="store_true", help="Full quality, as set in config.toml")
    p.add_argument("--jobs", type=int, default=0)
    p = add("finish", cmd_finish, "Join the final scenes, put the film in the output folder, clear the drafts.")
    p.add_argument("project")
    p.add_argument("--replace", action="store_true", help="Overwrite the film of the same name")
    p.add_argument("--keep-work", action="store_true", help="Keep the drafts")
    p = add("clean", cmd_clean, "Delete drafts and working files. Never sources or finished films.")
    p.add_argument("project", nargs="?")
    p.add_argument("--dry-run", action="store_true")
    p = add("config", cmd_config, "Print the settings in force.")
    p.add_argument("project", nargs="?")
    p.add_argument("--path", action="store_true", help="Print where your config.toml is")
    add("status", cmd_status, "Show films, projects and disk use.")
    add("doctor", cmd_doctor, "Check that everything works.")
    p = add("uninstall", cmd_uninstall, "Remove the runtime. Keeps settings and projects.")
    p.add_argument("--everything", action="store_true", help="Remove settings and projects too")
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    config.find_tools()
    try:
        return int(args.run(args) or 0)
    except subprocess.CalledProcessError as exc:
        print(f"manim-agent: this step failed: {' '.join(map(str, exc.cmd))}", file=sys.stderr)
    except (ValueError, OSError) as exc:
        print(f"manim-agent: {exc}", file=sys.stderr)
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
