"""Optional example: uv sync --extra typst, then render TypstFormula."""
from manim import Scene, MathTypst, Text, Write, UP


class TypstFormula(Scene):
    def construct(self):
        title = Text("The sum of the first n integers", font="sans-serif", font_size=34).to_edge(UP)
        formula = MathTypst(r"sum_(k=1)^n k = (n(n + 1)) / 2", font_size=64)
        self.add(title)
        self.play(Write(formula), run_time=1.5)
        self.wait(1.5)
