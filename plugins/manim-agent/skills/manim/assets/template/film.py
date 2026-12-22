"""Why odd numbers make squares. Two short chapters to replace with your own."""

import manim as m
from film_tools import AREA, BAD, DIM, FOCUS, GOOD, LABEL, MAIN, SERIF, Chapter, heading, words

LAYERS = (FOCUS, MAIN, GOOD, BAD)  # colours from [palette] in config.toml
STEP = 0.92


def layer(k):
    """The 2k+1 tiles that turn a square of side k into one of side k+1."""
    spots = [(k, j) for j in range(k + 1)] + [(i, k) for i in range(k)]
    tiles = [m.RoundedRectangle(width=0.82, height=0.82, corner_radius=0.08, stroke_width=2.5, color=LAYERS[k],
                                fill_color=LAYERS[k], fill_opacity=AREA).move_to([i * STEP, j * STEP, 0]) for i, j in spots]  # fmt: skip
    return m.VGroup(*tiles)


class TheGuess(Chapter):
    def construct(self):
        s, at = self.score, self.at
        s.harmony(at("look", 0.3), (50, 57, 64), duration=2.6)
        s.play(self)
        self.go(0.1, 0.8, m.FadeIn(heading("What do odd numbers add up to?")))
        odd, rows = [1, 3, 5], m.VGroup()
        for n in range(1, 4):
            total = words(str(sum(odd[:n])), 46, FOCUS, SERIF).move_to([2.6, 2.1 - 1.3 * n, 0])
            terms = words(" + ".join(map(str, odd[:n])), 42, font=SERIF).move_to([1.2, 2.1 - 1.3 * n, 0], aligned_edge=m.RIGHT)
            rows.add(m.VGroup(terms, total))
        for row, part in zip(rows, (0.28, 0.42, 0.68), strict=True):
            self.go(at("add", part), 0.5, m.FadeIn(row[0]))
        for row, part in zip(rows, (0.0, 0.15, 0.3), strict=True):
            self.go(at("look", part), 0.35, m.FadeIn(row[1], shift=0.15 * m.RIGHT))
        self.leave()


class TheCorner(Chapter):
    def construct(self):
        s, at = self.score, self.at
        times = [at("start", 0.05), at("start", 0.45), at("wrap", 0.05), at("wrap", 0.72)]
        s.growing_chord([t + 0.3 for t in times], (50, 57, 64, 66))  # one note joins with each layer
        s.play(self)
        square = m.VGroup(*[layer(k) for k in range(4)]).move_to([-2.2, -0.3, 0])
        counts = m.VGroup(*[words(f"+ {2 * k + 1}" if k else "1", 40, LAYERS[k], SERIF) for k in range(4)])
        counts.arrange(m.DOWN, buff=0.42, aligned_edge=m.RIGHT).move_to([3.0, -0.3, 0])
        self.go(0.05, 0.4, m.FadeIn(heading("Build the square one corner at a time")))
        for k, t in enumerate(times):
            tiles = m.LaggedStart(*[m.FadeIn(x, scale=0.7) for x in square[k]], lag_ratio=0.12)
            self.go(t, 0.9, tiles, m.FadeIn(counts[k]))
        last = square[3]
        self.go(at("why", 0.1), 1.0, square[:3].animate.set_opacity(DIM))
        self.go(at("why", 0.3), 0.8, m.Indicate(last[:3], color=m.WHITE), m.Indicate(last[4:], color=m.WHITE))
        same = words("one more on each side, and one in the corner", 27, LABEL).move_to([0, -3.3, 0])
        self.go(at("why", 0.62), 0.7, m.FadeIn(same), square[:3].animate.set_opacity(0.6))
        self.leave()
