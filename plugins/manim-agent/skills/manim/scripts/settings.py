"""Where things live, and how the three layers of settings combine. Standard library only."""

import os
import re
import sys
import tomllib
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
DEFAULTS = SKILL / "assets/config.toml"
ENGINES = ("kokoro", "command", "none")


def home():
    return Path(os.environ.get("MANIM_AGENT_HOME") or Path.home() / ".manim-agent").expanduser().resolve()


def python(name):
    """Interpreter of one private environment: render, voice or effects."""
    return home() / name / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def find_tools():
    """Apps opened from the Dock or a menu pass on a short PATH, without Homebrew, uv or LaTeX."""
    folders = [Path.home() / ".local/bin", Path.home() / ".cargo/bin"]
    if sys.platform == "darwin":
        folders += [Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path("/Library/TeX/texbin")]
        folders += sorted((Path.home() / "Library/TinyTeX/bin").glob("*"))
    else:
        folders += sorted((Path.home() / ".TinyTeX/bin").glob("*"))
    known = os.environ.get("PATH", os.defpath).split(os.pathsep)
    extra = [str(f) for f in folders if f.is_dir() and str(f) not in known]
    os.environ["PATH"] = os.pathsep.join(known + extra)


def read(path):
    try:
        return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path} is not valid TOML: {exc}") from exc


def load(project=None):
    """Shipped defaults, then your config.toml, then the film's own film.toml."""
    base = read(DEFAULTS)
    layers = [home() / "config.toml"] + ([Path(project) / "film.toml"] if project else [])
    for path in layers:
        for table, values in read(path).items():
            if table not in base:
                if path.name == "film.toml":
                    continue  # title, file, scenes
                raise ValueError(f"Unknown setting [{table}] in {path}")
            if not isinstance(values, dict):
                raise ValueError(f"[{table}] in {path} must be a table")
            for key, value in values.items():
                if key not in base[table]:
                    raise ValueError(f"Unknown setting {table}.{key} in {path}")
                old = base[table][key]
                number = isinstance(old, (int, float)) and isinstance(value, (int, float))
                if type(old) is not type(value) and not number or isinstance(value, bool):
                    raise ValueError(f"{table}.{key} in {path} should look like {old!r}")
                base[table][key] = value
    for key, value in base["palette"].items():
        if isinstance(value, str) and not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            raise ValueError(f'palette.{key} should be a colour like "#4FBBDE", not {value!r}')
        if not isinstance(value, str) and not 0 <= value <= 1:
            raise ValueError(f"palette.{key} is an opacity, from 0 to 1")
    if base["voice"]["engine"] not in ENGINES:
        raise ValueError(f"voice.engine must be one of {', '.join(ENGINES)}")
    if base["voice"]["engine"] == "command" and "{out}" not in " ".join(base["voice"]["command"]):
        raise ValueError("voice.command needs a program and an {out} placeholder")
    folder = base["output"]["folder"]
    if folder == "auto":
        folder = Path.home() / ("Movies" if sys.platform == "darwin" else "Videos") / "Manim Agent"
    base["output"]["folder"] = str(Path(folder).expanduser())
    return base
