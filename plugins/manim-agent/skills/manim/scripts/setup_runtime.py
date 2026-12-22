"""Build the private runtime in ~/.manim-agent. Shows a plan first and changes nothing before a yes."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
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
MARK = "manim-agent-home"  # proves that a folder is ours before anything in it is removed


def version():
    return json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))["version"]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(command, **kwargs):
    print("  $ " + " ".join(map(str, command)), flush=True)
    subprocess.run([str(c) for c in command], check=True, **kwargs)


def env_ready(name):
    stamp = home() / name / "installed"
    wanted = digest(SKILL / "requirements" / f"{name}.txt")
    return python(name).is_file() and stamp.is_file() and stamp.read_text().strip() == wanted


def install_env(name):
    folder, wanted = home() / name, SKILL / "requirements" / f"{name}.txt"
    folder.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
    run(["uv", "venv", "--quiet", "--clear", "--python", "3.12", folder / ".venv"], env=env)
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


def system_notes():
    """Things only the machine's own package manager should install."""
    install, notes = [], []
    if sys.platform == "darwin":
        have = shutil.which("pkg-config") and not subprocess.run(["pkg-config", "--exists", "cairo"], check=False).returncode
        if not have:
            if shutil.which("brew"):
                install.append(["brew", "install", "cairo", "pkg-config"])
            else:
                notes.append("Install Homebrew (https://brew.sh), then run: brew install cairo pkg-config")
    elif sys.platform.startswith("linux") and not (
        shutil.which("pkg-config") and not subprocess.run(["pkg-config", "--exists", "pangocairo"], check=False).returncode
    ):
        notes.append("First run: sudo apt install build-essential python3-dev libcairo2-dev libpango1.0-dev (or your distribution's equivalent)")
    if not (shutil.which("latex") and shutil.which("dvisvgm")):
        tex = "https://www.tug.org/mactex/" if sys.platform == "darwin" else "https://www.tug.org/texlive/"
        notes.append(f"Optional: LaTeX, needed only for typeset formulas (MathTex). Get it from {tex}")
    return install, notes


def setup(*, yes=False, dry_run=False, voice=True, effects=False, clients=None, source=REPOSITORY, link=True):
    if not shutil.which("uv"):
        raise ValueError("Install uv first: https://docs.astral.sh/uv/getting-started/installation/")
    root = home()
    if root.exists() and any(root.iterdir()) and not (root / MARK).is_file():
        raise ValueError(f"{root} exists and is not a Manim Agent folder. Set MANIM_AGENT_HOME to another path.")
    brew, notes = system_notes()
    steps = [(" ".join(c), lambda c=c: run(c)) for c in brew]
    envs = ["render"] + ["voice"] * voice + ["effects"] * effects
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
        steps.append((f"Write your settings to {config}", lambda: shutil.copyfile(DEFAULTS, config)))
    shortcut = Path.home() / ".local/bin/manim-agent"
    if link and shortcut.parent.is_dir() and not shortcut.exists() and not shortcut.is_symlink():
        steps.append((f"Link it as {shortcut}", lambda: shortcut.symlink_to(root / "bin/manim-agent")))
    for client in [c for c in ("claude", "codex") if shutil.which(c)] if clients is None else clients:
        if not registered(client):
            steps.append((f"Add the plugin to {client}", lambda c=client: [run(x) for x in client_commands(c, source)]))
    print("Manim Agent setup\n")
    for text, _ in steps:
        print(f"  • {text}")
    for note in notes:
        print(f"  ! {note}")
    if dry_run:
        return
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
