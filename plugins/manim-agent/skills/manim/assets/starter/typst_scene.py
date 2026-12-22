"""A formula without LaTeX. It needs the typst package, which manim-agent setup installs."""

import manim as m
import numpy as np


class TypstFormula(m.Scene):
    """Two copies of the staircase tile an n by n+1 rectangle."""

    def construct(self):
        n = 6
        step = 0.67
        origin = np.array([-3.4, -0.17, 0])
        title = m.Text("What if we use the same staircase twice?", font="serif", font_size=38).set_y(3.21)
        stairs = m.VGroup()
        for row in range(n):
            line = m.VGroup()
            for column in range(row + 1):
                center = origin + step * np.array([column - n / 2, (n - 1) / 2 - row, 0])
                line.add(
                    m.Square(
                        side_length=0.95 * step,
                        stroke_width=1.5,
                        color=m.BLUE_B,
                        fill_color=m.BLUE_D,
                        fill_opacity=0.78,
                    ).move_to(center)
                )
            stairs.add(line)
        single = m.MathTypst(r"1 + 2 + dots + n", font_size=45).move_to([3.11, 0.98, 0])
        self.add(title)
        self.play(
            m.LaggedStart(*[m.FadeIn(row) for row in stairs], lag_ratio=0.22), m.FadeIn(single), run_time=2.1
        )
        self.wait(1)
        other = stairs.copy().set_fill(m.GOLD_D, opacity=0.64).set_stroke(m.GOLD_A, width=1.6)
        self.play(m.Rotate(other, angle=m.PI, about_point=origin), run_time=2)
        pair = m.VGroup(stairs, other)
        width = m.Brace(pair, m.DOWN)
        height = m.Brace(pair, m.LEFT)
        dims = m.VGroup(
            width,
            height,
            m.MathTypst("n+1", font_size=32).next_to(width, m.DOWN, buff=0.1),
            m.MathTypst("n", font_size=32).next_to(height, m.LEFT, buff=0.12),
        )
        rule = m.MathTypst(r"2 (1+2+dots+n) = n (n+1)", font_size=40).move_to([3.05, 0.98, 0])
        if rule.width > 6.36:
            rule.scale_to_fit_width(6.36)
        self.play(m.FadeIn(dims), m.FadeTransform(single, rule), run_time=1.3)
        self.wait(1.4)
        formula = m.MathTypst(r"sum_(k=1)^n k = (n(n + 1)) / 2", font_size=54)
        formula.move_to([3.03, -0.77, 0])
        self.play(m.Write(formula), run_time=1.8)
        self.wait(2.2)
