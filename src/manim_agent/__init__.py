"""Run the plugin's own command from a Python package, for example through uvx."""

import sys
from pathlib import Path


def main():
    here = Path(__file__).resolve()
    options = (here.parent / "plugin", here.parents[2] / "plugins/manim-agent")
    scripts = next(p for p in options if p.is_dir()) / "skills/manim/scripts"
    sys.path.insert(0, str(scripts))
    import agent

    sys.exit(agent.main())
