"""Prove that this Manim works: text, a formula and a video in a scratch folder. The last line printed is JSON."""

import json
import platform
import shutil
import sys
from pathlib import Path

import manim as m

# What Manim's default template needs beyond BasicTeX or a bare TinyTeX.
PACKAGES = "sudo tlmgr install standalone luatex85 preview dvisvgm"


class Check(m.Scene):
    def construct(self):
        shown = m.VGroup(m.Text("Text"), m.MathTypst("sum_(k=1)^n k = (n(n+1))/2")).arrange(m.DOWN)
        self.play(m.FadeIn(shown), run_time=0.2)


def scene():
    """An error message, or nothing when a real video came out."""
    try:
        check = Check()
        check.render()
        movie = Path(check.renderer.file_writer.final_file_path)
        return "" if movie.stat().st_size else f"{movie.name} is empty"
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"


def latex():
    """Nothing when LaTeX is absent or works. Otherwise what is wrong and how to fix it."""
    if not shutil.which("latex"):
        return ""
    if not shutil.which("dvisvgm"):
        return f"LaTeX is installed without dvisvgm, so MathTex fails. Run: {PACKAGES}"
    try:
        m.MathTex(r"\int_a^b f(x)\,dx")
    except Exception as exc:
        logs = [p.read_text(errors="replace") for p in Path(m.config.media_dir).rglob("*.log")]
        errors = [line for text in logs for line in text.splitlines() if line.startswith("!")]
        return f"LaTeX cannot typeset a formula: {errors[0] if errors else exc}\nWith BasicTeX or TinyTeX, run: {PACKAGES}"
    return ""


if __name__ == "__main__":
    m.config.update({"quality": "low_quality", "format": "mp4", "media_dir": sys.argv[1], "progress_bar": "none", "verbosity": "CRITICAL"})
    print(json.dumps({"manim": m.__version__, "machine": platform.machine(), "scene": scene(), "latex": latex()}))
