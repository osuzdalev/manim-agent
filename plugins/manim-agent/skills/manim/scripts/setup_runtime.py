"""Build the private runtime in ~/.manim-agent. Shows a plan first and changes nothing before a yes."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from settings import DEFAULTS, SKILL, home, python

REPOSITORY = "osuzdalev/manim-agent"
MODELS = {
    "kokoro-v1.0.onnx": ("7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5", 325_532_387),
    "voices-v1.0.bin": ("bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d", 28_214_398),
}
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
PLUGIN = SKILL.parents[1]
SYSCTL = "/usr/sbin/sysctl"
MARK = "manim-agent-home"  # proves that a folder is ours before anything in it is removed


def version():
    return json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))["version"]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(command, **kwargs):
    print("  $ " + " ".join(map(str, command)), flush=True)
    subprocess.run([str(c) for c in command], check=True, **kwargs)


def ask(*command):
    """What a system command prints, or None if it is missing or fails."""
    try:
        result = subprocess.run(command, capture_output=True, text=True, env=build_env(command[0] != SYSCTL), check=False)
    except OSError:
        return None
    return None if result.returncode else result.stdout.strip()


def apple_silicon():
    """Also true for a program running under Rosetta, which believes it is on an Intel Mac."""
    return sys.platform == "darwin" and (platform.machine() == "arm64" or ask(SYSCTL, "-n", "hw.optional.arm64") == "1")


def build_env(native=True):
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
    if native and apple_silicon():
        env["PATH"] = "/opt/homebrew/bin" + os.pathsep + env.get("PATH", os.defpath)  # before an Intel Homebrew
    return env


def env_ready(name):
    stamp = home() / name / "installed"
    wanted = digest(SKILL / "requirements" / f"{name}.txt")
    return python(name).is_file() and stamp.is_file() and stamp.read_text().strip() == wanted


def install_env(name):
    folder, wanted = home() / name, SKILL / "requirements" / f"{name}.txt"
    folder.mkdir(parents=True, exist_ok=True)
    env = build_env()
    # Name the processor, or an Intel uv or Python would build an environment that cannot load Homebrew's cairo.
    wanted_python = "cpython-3.12-macos-aarch64-none" if apple_silicon() else "3.12"
    run(["uv", "venv", "--quiet", "--clear", "--python", wanted_python, folder / ".venv"], env=env)
    run(["uv", "pip", "install", "--quiet", "--python", python(name), "-r", wanted], env=env)
    (folder / "installed").write_text(digest(wanted) + "\n")


def install_model(name):
    want, _ = MODELS[name]
    target = home() / "voice" / name
    partial = target.with_suffix(".partial")
    print(f"  Downloading {name}", flush=True)
    try:
        with urllib.request.urlopen(MODEL_URL + name) as src, partial.open("wb") as out:
            shutil.copyfileobj(src, out, 1 << 20)
        if digest(partial) != want:
            raise ValueError(f"{name} did not match its published checksum. Nothing was installed.")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)


def install_app():
    """Keep a copy of the tools, so the command works with or without a plugin host."""
    target, fresh = home() / "app", home() / "app.new"
    if PLUGIN == target:
        return
    shutil.rmtree(fresh, ignore_errors=True)
    shutil.copytree(PLUGIN, fresh, ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    shutil.rmtree(target, ignore_errors=True)
    fresh.replace(target)
    command = home() / "bin/manim-agent"
    command.parent.mkdir(exist_ok=True)
    script = target / "skills/manim/scripts/agent.py"
    command.write_text(f'#!/bin/sh\nexec "{python("render")}" -B "{script}" "$@"\n')
    command.chmod(0o755)


def client_commands(client, source):
    ident = "manim-agent@manim-agent"
    if client == "claude":
        return [["claude", "plugin", "marketplace", "add", source], ["claude", "plugin", "install", ident, "--scope", "user"]]
    return [["codex", "plugin", "marketplace", "add", source], ["codex", "plugin", "add", ident]]


def registered(client):
    """Read each client's own record. Asking its command line can take minutes."""
    if client == "claude":
        record = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "plugins/installed_plugins.json"
    else:
        record = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    return record.is_file() and "manim-agent@manim-agent" in record.read_text(encoding="utf-8")


def system_notes(building=True):
    """What only the machine's own package manager should install: commands to run, advice, and what must come first."""
    install, notes, first = [], [], []
    if sys.platform == "darwin":
        native = apple_silicon()
        # Pycairo has no macOS wheel. It is compiled against Homebrew's cairo, for the same processor as Python.
        cairo = ask("pkg-config", "--variable=libdir", "cairo")
        if cairo is None or native and cairo.startswith("/usr/local/"):
            brew = shutil.which("brew", path=build_env()["PATH"])
            if brew and not (native and brew.startswith("/usr/local/")):
                rosetta = ["arch", "-arm64"] if native and platform.machine() != "arm64" else []
                install.append([*rosetta, "brew", "install", "cairo", "pkg-config"])
            else:
                kind = "This Homebrew is for Intel Macs. Install the Apple silicon one" if brew else "Install Homebrew"
                first.append(f"{kind} (https://brew.sh), then run: brew install cairo pkg-config")
        if building and ask("xcode-select", "-p") is None:
            first.append("Install Apple's command line tools, which compile Pycairo: xcode-select --install")
        if building and int((ask("sw_vers", "-productVersion") or "14").split(".")[0]) < 14:
            first.append("Update to macOS 14 or newer. PyAV and the narrator have no builds for older versions.")
    elif sys.platform.startswith("linux") and building and ask("pkg-config", "--exists", "pangocairo") is None:
        first.append("Run: sudo apt install build-essential python3-dev libcairo2-dev libpango1.0-dev (or your distribution's equivalent)")
    if not (shutil.which("latex") and shutil.which("dvisvgm")):
        tex = "https://www.tug.org/mactex/" if sys.platform == "darwin" else "https://www.tug.org/texlive/"
        notes.append(f"Optional: LaTeX, needed only for MathTex and Tex. MathTypst formulas work without it. Get it from {tex}")
    return install, notes, first


def check_render():
    """Render a short real scene with the private Manim, and typeset one LaTeX formula if LaTeX is there."""
    with tempfile.TemporaryDirectory() as folder:
        command = [str(python("render")), "-B", "-W", "ignore", str(SKILL / "scripts/check.py"), folder]
        result = subprocess.run(command, capture_output=True, text=True, cwd=folder, check=False)
    try:
        return json.loads(result.stdout.splitlines()[-1])
    except (IndexError, ValueError):
        return {"manim": "broken", "scene": (result.stderr or result.stdout)[-800:], "latex": ""}


def write_config(path, voice=True):
    """The shipped defaults, comments included. Without a narrator, films start out silent."""
    text = DEFAULTS.read_text(encoding="utf-8")
    path.write_text(text if voice else text.replace('engine = "kokoro"', 'engine = "none"'), encoding="utf-8")


def try_render():
    report = check_render()
    if report["scene"]:
        (home() / "render/installed").unlink(missing_ok=True)  # so the next setup builds it again
        raise ValueError(f"Manim is installed but cannot render. Run setup once more to rebuild it. The error was:\n{report['scene']}")
    print(f"  Manim {report['manim']} works.")
    if report["latex"]:
        print(f"  ! {report['latex']}")


def setup(*, yes=False, dry_run=False, voice=True, effects=False, clients=None, source=REPOSITORY, link=True):
    if not shutil.which("uv"):
        raise ValueError("Install uv first: https://docs.astral.sh/uv/getting-started/installation/")
    root = home()
    if root.exists() and any(root.iterdir()) and not (root / MARK).is_file():
        raise ValueError(f"{root} exists and is not a Manim Agent folder. Set MANIM_AGENT_HOME to another path.")
    envs = ["render"] + ["voice"] * voice + ["effects"] * effects
    brew, notes, first = system_notes(building=not all(map(env_ready, envs)))
    if voice and sys.platform == "darwin" and not apple_silicon():
        first.append("Add --no-voice. The narrator has no build for Intel Macs.")
    steps = [(" ".join(c), lambda c=c: run(c, env=build_env())) for c in brew]
    size = {"render": "Manim Community Edition", "voice": "the local narrator", "effects": "voice effects"}
    for name in envs:
        if not env_ready(name):
            steps.append((f"Install {size[name]} in {root / name}", lambda n=name: install_env(n)))
    for name, (want, length) in MODELS.items() if voice else ():
        path = root / "voice" / name
        if not path.is_file() or digest(path) != want:
            steps.append((f"Download {name} ({length / 1e6:.0f} MB) from the kokoro-onnx release", lambda n=name: install_model(n)))
    steps.append((f"Install the manim-agent command ({version()}) in {root / 'bin'}", install_app))
    config = root / "config.toml"
    if not config.is_file():
        steps.append((f"Write your settings to {config}", lambda: write_config(config, voice)))
    shortcut = Path.home() / ".local/bin/manim-agent"
    if link and shortcut.parent.is_dir() and not shortcut.exists() and not shortcut.is_symlink():
        steps.append((f"Link it as {shortcut}", lambda: shortcut.symlink_to(root / "bin/manim-agent")))
    for client in [c for c in ("claude", "codex") if shutil.which(c)] if clients is None else clients:
        if not registered(client):
            steps.append((f"Add the plugin to {client}", lambda c=client: [run(x) for x in client_commands(c, source)]))
    steps.append(("Render a short test scene", try_render))
    print("Manim Agent setup\n")
    for text, _ in steps:
        print(f"  • {text}")
    for note in notes:
        print(f"  ! {note}")
    for need in first:
        print(f"  ✗ First: {need}")
    if dry_run:
        return
    if first:
        raise ValueError("Nothing was changed. Do what is marked First above, then run setup again.")
    if not yes:
        if not sys.stdin.isatty():
            raise ValueError("Review the plan above, then run setup again with --yes.")
        if input("\nGo ahead? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Nothing was changed.")
            return
    root.mkdir(parents=True, exist_ok=True)
    (root / MARK).write_text("Created by Manim Agent. Everything here can be rebuilt except config.toml and projects/.\n")
    (root / "projects").mkdir(exist_ok=True)
    for text, action in steps:
        print(f"\n{text}", flush=True)
        action()
    print(f"\nReady. Settings: {config}\nRestart your agent, then ask it for a video.")


def uninstall(*, everything=False):
    root = home()
    if not (root / MARK).is_file():
        raise ValueError(f"{root} is not a Manim Agent folder")
    shortcut = Path.home() / ".local/bin/manim-agent"
    if shortcut.is_symlink() and shortcut.readlink() == root / "bin/manim-agent":
        shortcut.unlink()
    for name in ("render", "voice", "effects", "app", "bin"):
        shutil.rmtree(root / name, ignore_errors=True)
    if everything:
        shutil.rmtree(root)
        print(f"Removed {root}, projects included. Finished films were not touched.")
    else:
        print(f"Removed the runtime. Your settings and projects are still in {root}.")
    print("Remove the plugin with: claude plugin uninstall manim-agent@manim-agent, or codex plugin remove manim-agent@manim-agent")
