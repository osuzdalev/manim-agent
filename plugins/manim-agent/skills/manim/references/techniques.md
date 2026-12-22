# Parameter-driven techniques

Reusable CE 0.22 patterns, each with a tested scene in [assets/examples](../assets/examples). The ideas come from community posts collected at [The Manim Repository](https://themanimrepository.wordpress.com) (2022, mostly ManimGL or early CE). The example code is a fresh CE implementation, not a port; several of the original authors restrict reuse of their code.

## One tracker, everything derived

Most explanatory motion is a single parameter: an angle, a step size, a multiplier, time. Hold it in one `ValueTracker` and compute every dependent object from it: positions, curves, labels, colours. Animate the tracker, never the dependents. Then the picture is a pure function of the parameter, reproducible at any frame rate, and two dependents can never drift apart.

- `always_redraw(builder)` or `m.add_updater(lambda m: m.become(builder()))` for geometry that is easiest to rebuild. Keep the builder cheap: no `MathTex`, no large surfaces.
- Readouts: `DecimalNumber(..., mob_class=Text)` updated with `set_value` and re-anchored with `next_to` to a fixed label. Position it once before adding it, because updaters do not run before the first frame.
- Use `rate_func=linear` when the parameter is physical (time, rolling angle) and its speed carries meaning. Use easing for presentational changes.
- Precompute a whole family (175 trees, one per angle) and chain `ReplacementTransform`s only when the shapes cannot be computed per frame. A tracker sweep is one animation, renders faster, and caches as a single partial movie.

## Rolling, roulettes, and traced loci (`RollingCycloid`)

Rolling without slipping is a rotation by θ about the centre plus a translation by the arc length rθ. Rebuild the wheel from a reference copy on each frame: `base.copy().rotate(-θ, about_point=c0).shift(RIGHT * r * θ)`. Do **not** write `wheel.animate.shift(...).rotate(...)`: `.animate` interpolates points in a straight line between endpoints, so the wheel slides and shrinks instead of rolling.

Trace a point with `TracedPath(dot.get_center)`. A trace grows only while its point moves. Call `trace.clear_updaters()` before moving the source elsewhere, or use `dissipating_time` for a fading trail. Epicycles, hypocycloids, linkages, and Lissajous tables are the same structure: a time tracker, positions as closed-form functions of t, guide lines through `always_redraw`, and traces through `TracedPath`. Run exactly one period (the least common multiple of the speed ratios) instead of detecting wrap-around per frame.

## Many segments, one mobject (`TimesTableSweep`)

Hundreds of `Line` objects rebuilt per frame are slow. Put all segments in **one** `VMobject` with one subpath each, using `start_new_path(p)` then `add_line_to(q)`. A 200-chord sweep then rebuilds in milliseconds. The same applies to thousands of filled triangles (`sierpinski` helper): one VMobject with closed subpaths, `stroke_width=0`. Use separate submobjects only when the pieces need individual colours, identities, or animations.

## Refinement toward a limit (`LineIntegralCurtain`)

For "as n → ∞" stories (Riemann sums, secant polylines, polygon approximations), write a builder `make(n)` and play `Transform(shown, make(n_next))` for a few increasing n. `Transform` aligns differing submobject counts. Alternatively drive a continuous step size through a tracker. Use stroke width proportional to the element size, or zero, so thin pieces do not merge into a grey smear. Keep the count modest in Cairo (tens to a few hundred).

To raise bars from a baseline: `save_state()` each bar, `stretch(0.01, dim, about_point=baseline)`, then `LaggedStart(*[Restore(b) for b in bars])`.

## Unrolling a curve: a scalar line integral

`∫_C f ds` becomes visible as a curtain of panels between the curve and the surface `z = f(x, y)`, then becomes an ordinary area when each panel moves to a straight baseline with width equal to its arc-length element `ds_i`. Build both arrangements as `VGroup`s of `Polygon`s with matching vertex order and `Transform` one into the other. Finish with `move_camera(phi=90°, theta=-90°)` to view the flat strip head-on. Use the midpoint parameter for panel height and the chord length for width; say on screen that it is a Riemann approximation.

## Seamless loop zoom into a self-similar figure (`SierpinskiLoopZoom`)

- **Zoom about the fixed point of a similarity map.** Then the end frame is a scaled copy of the start frame. With a wide 16:9 frame, choose a fixed point whose scaled frame contains *no neighbouring copies*. For a Sierpiński triangle, use the apex with the base flush against the bottom edge of the frame. A base corner pulls the adjacent sub-triangle into view.
- **Zoom exponentially, not linearly.** Make height `h0 · 2^(-s)` and centre `P + (c0 - P) · 2^(-s)` functions of a tracker `s ∈ [0, 1]` with `rate_func=linear`. Linear interpolation of `frame.animate.set(height=…)` changes the perceived zoom speed by a factor of 2 across the move, which creates a visible hitch at the loop point.
- **Add the camera frame to the scene** (`self.add(self.camera.frame)`) before giving it an updater. It is not a scene member by default, and its updaters silently never run.
- **Finite depth.** Choose depth from output resolution (finest pieces about 6 px). Fade in the next level's holes during the zoom (black on the black background), so the final frame's detail equals the first frame's exactly.
- Verified on Cairo at 480p15: start and end brightness match, and the wrap-around difference equals an ordinary frame-to-frame difference.

## Precompute numerical motion

Integrating an ODE inside a `dt` updater makes the trajectory depend on frame rate and quality flag, which matters especially for chaotic systems. Solve once (for example `scipy.integrate.solve_ivp` with explicit tolerances and `t_eval`), then reveal by interpolating along a time tracker. See [complex-examples.md](complex-examples.md).

## Pitfalls confirmed on 0.22.1

- `point_from_proportion(α)` estimates lengths to choose a Bézier segment, then uses its local parameter. For `CubicBezier(ORIGIN, ORIGIN, ORIGIN, 4*RIGHT)`, α = 0.5 gives x = 0.5 even though half the distance is x = 2. For physical time, evaluate the model directly. For approximate constant speed, sample sufficiently many points, sum the distances between samples, and invert that table with `np.interp`. Refine until intermediate positions agree within the desired tolerance. The [mirror film](../assets/films/mirror.py) uses the exact two leg lengths.
- `wait()` renders a frozen frame unless something has a time-based updater (a parameter literally named `dt`), the scene has updaters, `stop_condition` is set, or `always_update_mobjects` is true. Use `self.wait(d, frozen_frame=False)` for non-`dt` updaters that must keep running.
- Updaters do not run before the first frame. Lay out tracker-driven labels before adding them.
- Several `.animate` builders on the **same** mobject in one `play()` conflict and only the last wins. In a test, `play(s.animate.shift(RIGHT*2), s.animate.set_color(RED))` left the square at the origin. Chain them instead: `s.animate.shift(RIGHT*2).set_color(RED)`.
- Closures in loops bind late: `lambda m: m.move_to(f(i))` sees the last `i`. Bind with a default argument (`lambda m, i=i: ...`). `axes.plot` samples immediately, so it is safe; updaters and `always_redraw` are not.
- Unseeded randomness makes renders non-reproducible. Seed `random` and NumPy generators explicitly.
- `Transform` between surfaces or groups of different resolution aligns mismatched pieces slowly and messily. Build source and target at the same resolution.
