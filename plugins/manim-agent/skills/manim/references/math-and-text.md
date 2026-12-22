# Mathematical content and typesetting

## Text engines

Use `Text` for prose, `MarkupText` for styled prose, `MathTex` for LaTeX math, and `Tex` for LaTeX text. Do not write formulas as Unicode lookalikes just to bypass a missing math renderer. If TeX is unavailable, repair it or use Typst as described below.

Use raw Python strings for TeX. Build formulas from meaningful parts with separate arguments (`MathTex("x^2", "+", "y^2", "=", "1")`) or deliberate `{{ ... }}` groups (`MathTex(r"{{a}}^2 + {{b}}^2")` gives the parts `a`, `^2 + `, `b`, `^2`). Keep TeX groups syntactically valid when splitting. Inspect the resulting parts when matching or coloring; a glyph's numeric index is not a stable semantic identifier.

**Changed since the 0.20 MathTex rewrite (verified on 0.22.1):**
- `substrings_to_isolate` and `tex_to_color_map` **no longer split** the formula into submobjects. `MathTex(r"x^2+y^2=1", substrings_to_isolate=["x","y"])` has `len() == 1`. The isolated pieces can be colored and found (`set_color_by_tex`, `get_part_by_tex`), but `TransformMatchingTex` sees one part and simply fades the whole equation. For matching or indexing, use separate arguments or `{{ }}`.
- Space-joined `{{ }}` groups add **whitespace-only parts**. `MathTex(" ".join("{{ " + t + " }}" for t in terms))` gives 13 parts for 7 terms: each `" "` between `}} {{` becomes its own part, so index-based code goes out of step. Pass terms as separate arguments, `MathTex(*terms)`, for exactly one part per term. Separate arguments may be unbalanced, as in `r"\frac{", "f(x)", "}{", "dx", "}"`, which isolates a numerator. This is how to colour inside a fraction without glyph indices.
- Glyph order is not stable. In `MathTex(r"\frac{df}{dx}")[0]`, CE gives d, f, bar, d, x, while ManimGX gives d, f, d, x, bar. Never colour or match by glyph index; isolate the piece as its own part instead.
- `get_part_by_tex` and `set_color_by_tex` match **exact** part strings only. With parts `"x^2", "+", "y^2"`, `get_part_by_tex("y")` returns `None` and `set_color_by_tex("y", RED)` silently does nothing. Check for `None`. `index_of_part_by_tex` was removed; use `index_of_part(part)`.

`TransformMatchingTex` matches TeX parts, not mathematical equivalence. Choose explicit matching, `key_map`, or a staged replacement when a repeated symbol has ambiguous correspondence. After a matching transform, retain the target object reference. Avoid isolating a substring so broadly that unrelated occurrences change color.

Use `DecimalNumber.set_value()` for changing numeric labels. Its default typesetter may require TeX; `mob_class=Text` provides a plain-text path. Fix the anchor when digit count changes so the label does not wobble. Do not construct a new MathTex per frame.

For `DecimalMatrix`, pass entry formatting through `element_to_mobject_config`, for example `{"num_decimal_places": 2, "font_size": 25}`. `num_decimal_places` is an entry option, not a top-level matrix constructor argument. Calculate with full-precision arrays and identify displayed values as rounded when showing a numerical derivation.

Pango text can use ligatures; character indices need not map to one visible glyph each. Only disable ligatures when character-level manipulation needs it and the writing system permits it. Check the actual rendered script and font. Escape user text used as Pango markup.

**Formulas without LaTeX.** `MathTypst(r"sum_(k=1)^n k = (n(n+1))/2")` uses the Typst compiler that setup installs. Name parts with `{{ }}`: in `eq = MathTypst("{{ a + b : lhs }} = {{ c }}")`, `eq.select("lhs")` is the labelled part and `eq.select(0)` the first unlabelled one. `TransformMatchingTex` is specific to TeX; do not assume it understands MathTypst. See the [Typst starter](../assets/starter/typst_scene.py).

Several classes typeset with LaTeX by default and fail without it (`No such file or directory: 'latex'`). Verified replacements:

| Class | Without LaTeX |
| --- | --- |
| `DecimalNumber`, `Integer` | `mob_class=Text` |
| Axis numbers | `axis_config={"include_numbers": True, "label_constructor": Text}` |
| `get_axis_labels`, `get_graph_label`, `LabeledDot` | Pass a `Text` or `MathTypst` object instead of a string |
| `BarChart` | `"label_constructor": Text` in both `x_axis_config` and `y_axis_config` |
| `BraceLabel` | `label_constructor=MathTypst` |
| `MathTable` | `Table`, or `element_to_mobject=MathTypst` |
| `Graph(labels=True)` | `labels={v: Text(str(v), color=BLACK) for v in vertices}` |
| `Matrix`, `Title` | None. Even the brackets of a `Matrix` are LaTeX |

## Graphs and geometric meaning

- Define mathematical functions separately from visual coordinates. Place points using `axes.c2p(x, y)`, never `[x, y, 0]` unless those are intentionally scene coordinates.
- Specify domains, ranges, and sampling. Split a discontinuous curve across singularities rather than drawing a false connecting segment. Mask nonfinite values and check boundary cases.
- Label nonuniform or logarithmic axes explicitly. If geometry represents an angle, distance, or slope visually, equal x/y unit scales may be necessary; otherwise explain the scaling.
- `Axes.plot`, `ParametricFunction`, `ImplicitFunction`, `get_area`, and Riemann rectangles cover distinct mathematical constructions. Choose the object that represents the claim, not the one that is easiest to animate.
- A numerical approximation is not a proof. State approximations and show convergence honestly. Never evaluate a secant at a zero denominator; show the tangent analytically or make the limiting step explicit.
- Compare a derivation's algebra with numeric spot checks and known limits. Plotting can conceal algebraic or domain errors.
- Useful 0.22 constructions:
  - `get_graph_label`, `get_vertical_line`, `get_T_label`, `i2gp(x, graph)`, `get_secant_slope_group`
  - `get_area(graph, x_range, bounded_graph=g2)` for the region between curves
  - `get_riemann_rectangles(..., input_sample_type="left"|"right"|"center", bounded_graph=…)`
  - `plot_line_graph(xs, ys)`, which returns a `VDict` with keys `line_graph` and `vertex_dots`
  - `plot_implicit_curve`, `plot_derivative_graph`, `plot_antiderivative_graph`
  - `axes @ (x, y)`, the same as `c2p`
- Planes: `ComplexPlane().n2p(z)` with `ApplyComplexFunction` / `ComplexHomotopy` (call `prepare_for_nonlinear_transform()` first on a plane you deform); `PolarPlane(...).pr2pt(r, θ)`.
- Fields: `ArrowVectorField`; `StreamLines(...).start_animation(warm_up=True, flow_speed=1)`, then `wait`, then `self.play(sl.end_animation())`.
- `BarChart` defaults to non-palette colors. Always pass `bar_colors=[BLUE, GREEN, …]`.
- Tables (`Table`, `MathTable`, `DecimalTable`, `IntegerTable`): cell positions are **1-indexed and include label rows and columns**. `get_entries_without_labels()` returns the data alone.
- Annotations: `Brace`/`BraceLabel`/`BraceBetweenPoints`, `Angle(l1, l2, quadrant=…)` with `Angle.from_three_points`, `RightAngle`, `LabeledDot`, `LabeledLine`, `DashedVMobject`, `SurroundingRectangle(mob, buff=…)` (keyword-only), boolean shapes `Union`/`Intersection`/`Difference`/`Exclusion`.

## Layout

Lay out the main diagram first. Reserve only the space needed for a question, labels or a later comparison. Derive spacing from object bounds with `next_to`, `align_to`, and `arrange`. Use `scale_to_fit_width` only if it preserves legibility. Respect the actual configured frame; portrait output needs a different composition, not just a cropped landscape render. Inspect intermediate states, since a valid final layout can hide overlap during transforms.

Sources: [text guide](https://docs.manim.community/en/stable/guides/using_text.html), [coordinate systems](https://docs.manim.community/en/stable/reference/manim.mobject.graphing.coordinate_systems.Axes.html), [matching transforms](https://docs.manim.community/en/stable/reference/manim.animation.transform_matching_parts.TransformMatchingTex.html).
