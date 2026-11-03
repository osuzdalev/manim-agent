#!/usr/bin/env python3
"""Report the selected Python environment; no installs or scene execution."""
import importlib
import importlib.metadata
import json
import platform
import shutil
import sys


def diagnose():
    packages = {}
    for name in ("manim", "manimpango", "pycairo", "av", "pillow", "typst"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    imports = {}
    for name in ("manim", "manimpango", "cairo", "av", "PIL"):
        try:
            importlib.import_module(name)
            imports[name] = "ok"
        except Exception as exc:
            imports[name] = f"{type(exc).__name__}: {exc}"
    report = {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "platform": platform.platform(),
        "packages": packages,
        "imports": imports,
        "optional_executables": {
            name: shutil.which(name)
            for name in ("uv", "uvx", "latex", "dvisvgm", "xelatex", "ffmpeg", "ffprobe", "manimgx")
        },
        "large_scene_engine": "ManimGX runs from its own Python 3.13+ tool env (uvx --python 3.13 --from manimgx manimgx); see references/manimgx.md.",
        "note": "Imports do not verify TeX packages, font availability, graphics contexts, or a complete render.",
    }
    return report


if __name__ == "__main__":
    result = diagnose()
    print(json.dumps(result, indent=2))
    sys.exit(0 if all(v == "ok" for v in result["imports"].values()) else 1)
