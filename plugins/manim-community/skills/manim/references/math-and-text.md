# Mathematical content and typesetting

## Text engines

Use `Text` for prose, `MarkupText` for styled prose, `MathTex` for LaTeX math, and `Tex` for LaTeX text. Do not write formulas as Unicode lookalikes just to bypass a missing math renderer. If TeX is unavailable, repair it or offer Typst when appropriate.

Use raw Python strings for TeX. Build formulas from meaningful isolated parts (`MathTex("x", "+", "1", "=", "2")`, `substrings_to_isolate`, or deliberate `{{ ... }}` groups). Keep TeX groups syntactically valid when splitting. Inspect the resulting parts when matching or coloring; a glyph's numeric index is not a stable semantic identifier.

`TransformMatchingTex` matches TeX parts, not mathematical equivalence. Choose explicit matching, `key_map`, or a staged replacement when a repeated symbol has ambiguous correspondence. After a matching transform, retain the target object reference. Avoid isolating a substring so broadly that unrelated occurrences change color.

Use `DecimalNumber.set_value()` for changing numeric labels. Its default typesetter may require TeX; `mob_class=Text` provides a plain-text path. Fix the anchor when digit count changes so the label does not wobble. Do not construct a new MathTex per frame.

For `DecimalMatrix`, pass entry formatting through `element_to_mobject_config`, for example `{"num_decimal_places": 2, "font_size": 25}`. `num_decimal_places` is an entry option, not a top-level matrix constructor argument. Calculate with full-precision arrays and identify displayed values as rounded when showing a numerical derivation.

Pango text can use ligatures; character indices need not map to one visible glyph each. Only disable ligatures when character-level manipulation needs it and the writing system permits it. Check the actual rendered script and font. Escape user text used as Pango markup.

Current Typst support is optional. A basic expression is `MathTypst(r"sum_(k=1)^n k = (n(n+1))/2")`. Label/select subexpressions with its own API. `TransformMatchingTex` is specific to TeX; do not assume it understands MathTypst. See the optional starter scene and installed docs for selection syntax.

## Graphs and geometric meaning

- Define mathematical functions separately from visual coordinates. Place points using `axes.c2p(x, y)`, never `[x, y, 0]` unless those are intentionally scene coordinates.
- Specify domains, ranges, and sampling. Split a discontinuous curve across singularities rather than drawing a false connecting segment. Mask nonfinite values and check boundary cases.
- Label nonuniform or logarithmic axes explicitly. If geometry represents an angle, distance, or slope visually, equal x/y unit scales may be necessary; otherwise explain the scaling.
- `Axes.plot`, `ParametricFunction`, `ImplicitFunction`, `get_area`, and Riemann rectangles cover distinct mathematical constructions. Choose the object that represents the claim, not the one that is easiest to animate.
- A numerical approximation is not a proof. State approximations and show convergence honestly. Never evaluate a secant at a zero denominator; show the tangent analytically or make the limiting step explicit.
- Compare a derivation's algebra with numeric spot checks and known limits. Plotting can conceal algebraic or domain errors.

## Layout

Reserve space for a title, primary diagram, and explanation. Derive spacing from object bounds with `next_to`, `align_to`, and `arrange`. Use `scale_to_fit_width` only if it preserves legibility. Respect the actual configured frame; portrait output needs a different composition, not just a cropped landscape render. Inspect intermediate states, since a valid final layout can hide overlap during transforms.

Sources: [text guide](https://docs.manim.community/en/stable/guides/using_text.html), [coordinate systems](https://docs.manim.community/en/stable/reference/manim.mobject.graphing.coordinate_systems.Axes.html), [matching transforms](https://docs.manim.community/en/stable/reference/manim.animation.transform_matching_parts.TransformMatchingTex.html).
