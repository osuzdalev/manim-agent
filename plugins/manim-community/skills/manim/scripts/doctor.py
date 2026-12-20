"""Report the selected Python environment; no installs or scene execution."""

import importlib
import importlib.metadata
import json
import platform
import shutil
import sys
import tomllib
from pathlib import Path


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
        except Exception as exc:  # noqa: BLE001 - report native loader and package initialization failures
            imports[name] = f"{type(exc).__name__}: {exc}"
    project = Path.cwd() / "pyproject.toml"
    pins = []
    if project.is_file():
        with project.open("rb") as f:
            deps = tomllib.load(f).get("project", {}).get("dependencies", [])
        pins = [s for s in deps if s.startswith("manim==")]
    warnings = []
    if pins and f"manim=={packages['manim']}" not in pins:
        warnings.append("CE version differs from the project pin. Select the project's environment.")
    if not (shutil.which("latex") and shutil.which("dvisvgm")):
        warnings.append("The full example films use latex and dvisvgm. The graph starter uses Pango.")
    if packages["av"] in {"18.1.0", "19.0.1"}:
        warnings.append(
            "This PyAV build was withdrawn. Update the project's PyAV lock before decoding audio."
        )
    voice = Path.home() / ".local/share/manim-studio/narration"
    runtime = voice / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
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
        "project_pins": pins,
        "warnings": warnings,
        "local_guide_voice_files_present": all(
            p.is_file() for p in (runtime, voice / "kokoro-v1.0.onnx", voice / "voices-v1.0.bin")
        ),
        "note": "Imports do not verify TeX packages, font availability, graphics contexts, or a complete render.",
    }
    return report


if __name__ == "__main__":
    result = diagnose()
    print(json.dumps(result, indent=2))
    sys.exit(0 if all(v == "ok" for v in result["imports"].values()) else 1)
