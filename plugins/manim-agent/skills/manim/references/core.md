# Core model and debugging

## Objects and identity

`Mobject` holds geometry, children, and updaters. `VMobject` represents vector paths using Bézier control points. `VGroup` is for vectorized objects; use `Group` when mixing image mobjects and vector objects. A group's transformations affect its family; sharing the same child between groups can make later ownership and removal surprising.

`Scene.add()` establishes visible membership and drawing order. `z_index` helps express layering. Keep semantic references to objects rather than rediscovering them through group or glyph indices.

Mental model, verified on 0.22.1:

- **Points.** A `VMobject`'s `points` are an (N, 3) array of cubic Bézier curves, 4 points per curve; a `Square` has 16 points. Animations iterate over `family_members_with_points()`. `Transform` first aligns point counts and submobject counts, which explains odd morphs between dissimilar shapes. Path tools include `start_new_path`, `add_line_to`, `add_cubic_bezier_curve_to`, `set_points_as_corners`, `set_points_smoothly`, `get_subcurve`, `pointwise_become_partial`, `reverse_direction`, `point_from_proportion` (weights whole segments by their approximate lengths, then uses the local Bézier parameter), and `proportion_from_point`.
- **Draw order.** Cairo flattens every family on screen and stable-sorts by `z_index`, so `z_index` works across groups. Use `set_z_index(v, family=True)`; a child added later keeps z = 0. Otherwise add order wins, and re-adding moves an object to the top. `add_foreground_mobjects` keeps objects above later additions. `bring_to_front` belongs to `Scene`, not `Mobject`.
- **Group vs VGroup.** `VGroup(ImageMobject(...))` raises `TypeError`. Use `Group`.
- **Magic accessors.** `Mobject.__getattr__` fabricates `get_*`/`set_*`. A misspelled or removed method does not raise at lookup: `ax.get_graph` (now `plot`) fails later with a confusing `TypeError`, and `sq.set_colour(RED)` only sets an attribute named `colour` (with a deprecation warning) and leaves the color unchanged.

- `Transform(a, b)` changes `a` into the target appearance; `a` remains the scene object. Subsequent operations usually target `a`.
- `ReplacementTransform(a, b)` removes `a` and installs `b`; subsequent operations target `b`.
- `TransformFromCopy(a, b)` is useful when a source must remain as evidence.
- `.animate` builds a target state and interpolates. A full-turn `.animate.rotate(TAU)` can have identical endpoints; use `Rotate` when the rotation path itself matters.
- Animating a group and one of its children in the same play conflicts **without any warning**. In a test, `play(group.animate.shift(RIGHT), child.animate.set_color(RED))` left the child behind. Give each visible part a single owner. Chain operations on one `.animate` builder. Two simultaneous animations mutating the same object can conflict.
- Reuse an object or a copy intentionally. Adding both a transformed object and its target can create overlapping duplicates.

## Timeline and dependencies

`self.play()` accepts animations; `run_time` and `rate_func` describe their timeline. `LaggedStart` staggers starts, while `Succession` expresses serial execution. Parent timing can rescale child timing. Choose `linear` when uniform physical or parameter speed matters; default easing is often appropriate for presentation movement.

Use `ValueTracker` for a parameter and derive all dependent geometry from it. Change existing points or positions in an updater when cheap; use `always_redraw` for geometry that is simplest to reconstruct. It reconstructs each frame, so avoid regenerating text, large surfaces, or expensive calculations inside it.

Time-based updaters should accept a parameter literally named `dt`; Manim detects this name. Integrate with `dt`, not a fixed per-frame step. For reproducible scientific motion, compute positions from a time/parameter tracker instead of accumulating integration error. Add a self-updating tracker to the scene so it receives updates. Freeze closure loop variables when generating several updaters.

Per frame, in this order:
1. Animations interpolate.
2. Mobject updaters run, in scene add order, parent before children, and each object's updaters in insertion order.
3. Scene updaters (`self.add_updater(lambda dt: ...)`) run last.

`add_updater(f, index=0, call_updater=True)` controls position and an immediate first call. Otherwise updaters first run on the first rendered frame, so lay out tracker-driven labels before adding them. `mob.always.next_to(other, UP)` (new in 0.20) evaluates its arguments once, so it cannot follow `tracker.get_value()`.

Animation lifecycle: `begin()` copies `starting_mobject`, suspends updaters, and calls `interpolate(0)`. Each frame calls `interpolate(alpha)`, then `interpolate_mobject`, then `interpolate_submobject` per family member. `finish()` calls `interpolate(1)` and resumes updaters. The scene passes **raw linear alpha**; `rate_func` and `lag_ratio` are applied in `get_sub_alpha`. A subclass overriding `interpolate_mobject` must apply `self.rate_func(alpha)` itself. Custom rate lambdas are not clamped, while built-ins are. `there_and_back`, `wiggle`, and `there_and_back_with_pause` end where they started. `AnimationGroup` defaults to `rate_func=linear`; `LaggedStart` has `lag_ratio=0.05` and `Succession` has `lag_ratio=1`. `self.play(..., run_time=0)` raises an error; use `Add` inside a `Succession` or simply `self.add`. `.animate(run_time=…, rate_func=…)` sets per-animation timing. `.animate.become(other)` works and chains. `@override_animate(method)` gives a class a custom `.animate.method()`.

An animation normally suspends the animated object's own updaters. If a derived object jumps back, animate its tracker rather than fighting its updater. Clear obsolete updaters before transforming an object into an independent role. Ensure dependency objects update before their dependents when same-frame order matters.

## Render pipeline, verified at 0.22.1

CLI/config → scene construction and session snapshot → `Scene.render()` → `Manager` lifecycle → `setup()`, `construct()`, `tear_down()`, `post_construct()` → renderer completion and output.

Within an ordinary Cairo play call: compile animations, resolve caching/skipping, begin animations, advance time and interpolate, run mobject/scene updates, capture frames, encode partial movies, finish/clean up. Partial movies are assembled by the file writer. Camera rasterization, animation time, and output encoding are different failure domains.

The `Manager` coordinates the lifecycle but the renderer and scene still implement much of the loop. It is an incremental refactor, not a reason to write custom managers for normal scenes. Implement a public `Animation` subclass only when ordinary composition and updaters do not express the needed motion.

## Diagnose by failure boundary

| Symptom | First check |
| --- | --- |
| Import failure | Exact interpreter, `manim` package version, native dependency load |
| TeX exception | First compiler error in generated `.log`; compile smallest expression |
| Looks right statically, fails in motion | Identity after transforms, updater suspension, conflicting animations |
| Object never changes during wait | Whether it is in the scene, time updater signature, frozen wait |
| Plot or label is misplaced | Use axes `c2p`/`p2c`; distinguish data units from scene units |
| Old output appears | Exact file and render command, caching; retry affected scene with `--disable_caching` |
| Good frames, failed movie | Container/codec/alpha combination and PyAV diagnostics |
| OpenGL-only failure | CE renderer support, GPU context, installed-version API |

For deeper investigation inspect the installed release's source: `scene/scene.py`, `manager.py`, `renderer/cairo_renderer.py`, `animation/animation.py`, `mobject/mobject.py`, and `scene/scene_file_writer.py`. The official deep dive includes historical details; verify lower-level claims against the actual release.

Sources: [internals guide](https://docs.manim.community/en/stable/guides/deep_dive.html), [release source](https://github.com/ManimCommunity/manim/tree/v0.22.1/manim).
