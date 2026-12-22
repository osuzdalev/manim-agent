# Cameras, 3D, performance, and audio

## Cameras

For a 2D zoom/pan use `MovingCameraScene` and animate `self.camera.frame`. Save and restore the frame when returning to an overview. Reconsider text size under zoom; a camera move can turn a readable label into a crop. For shot language and easing choices, see [cinematography.md](cinematography.md).

Verified on 0.22.1 (Cairo):

- **Add the frame before giving it updaters.** `self.camera.frame` is not a scene member. `frame.add_updater(...)` silently never runs until `self.add(self.camera.frame)`. Gallery examples only work because an earlier `frame.animate` play added it implicitly. Call `frame.clear_updaters()` when you're done.
- **Stroke width is in world units.** Zooming to width/4 makes every line four times as thick on screen, and at 40× grid lines become bars. Compensate with an updater: `m.set_stroke(width=w * frame.width / W0)`. Text and fills scale with zoom by design.
- **Zoom about a point** with `frame.animate.scale(k, about_point=p)`, which keeps `p` fixed on screen. For a constant perceived zoom speed, use the exponential `zoom_to` helper in [assets/examples/camera.py](../assets/examples/camera.py).
- `self.camera.auto_zoom(mobs, margin=…)` returns an `.animate` builder; `animate=False` applies it immediately. The margin is added once to the full dimension (half per side). It is for xy-plane content only.
- MovingCameraScene has no fixed-in-frame mechanism. Keep a caption on screen with an updater that rescales it by `frame.width / W0` and positions it relative to `frame.get_center()`.
- `ZoomedScene` magnifier: `self.play(Create(self.zoomed_camera.frame))`, then `self.activate_zooming()`, then `self.play(self.get_zoomed_display_pop_out_animation())`. Reverse it with `rate_func=lambda t: smooth(1 - t)`. Moving or scaling `zoomed_camera.frame` pans or zooms the inset live. Keep the frame and display at the same aspect ratio.

For 3D use `ThreeDScene`, `ThreeDAxes`, `Surface`, and the public `set_camera_orientation`, `move_camera`, and ambient rotation methods. Angles are radians; multiply degree values by `DEGREES`. Put screen-space titles and equations in `add_fixed_in_frame_mobjects`; world-attached labels may need fixed orientation. Do not assume the 2D camera's frame API works identically in 3D or with OpenGL.

3D camera facts verified on 0.22.1:

- There is no `self.camera.frame` in `ThreeDScene`. Use `zoom=` and `frame_center=` (a point or mobject, not tracked afterwards).
- `move_camera(...)` animates the camera's trackers (`phi_tracker`, `theta_tracker`, `gamma_tracker`, `zoom_tracker`, `focal_distance_tracker`). For an *eased* orbit, animate a tracker directly: `self.play(self.camera.theta_tracker.animate.increment_value(PI/2), run_time=5)`. Ambient rotation cannot ease in or out.
- `begin_ambient_camera_rotation(rate, about="theta"|"phi"|"gamma")` is unbounded; `about="phi"` passes 90° and goes under the surface. `stop_ambient_camera_rotation(about=…)` must name the same axis. `stop_3dillusion_camera_rotation()` clears **all** theta/phi updaters.
- `add_fixed_in_frame_mobjects` pins to the screen and ignores zoom and frame_center. `add_fixed_orientation_mobjects` keeps a 3D position but always faces the camera, which suits axis labels. World-space `Text` smears at grazing angles. Both calls `add` immediately, so register first, `remove`, then animate in with `Write`/`FadeIn`.
- Only `shade_in_3d` mobjects are depth-sorted. Plain `Dot` and `Line` are painted on top of opaque surfaces even when behind them. Use `Dot3D`, `Line3D`, or `.set_shade_in_3d(True)`. Sorting uses submobject centres (painter's algorithm), so intersecting surfaces can still mis-sort.
- `self.camera.light_source` is fixed in world space (it does not orbit with the camera). Move it with `.move_to()`.

Start surfaces at modest resolution. Test occlusion, mesh density, orientation, and apparent scale from the actual camera. Cairo and OpenGL have different capabilities and behavior; render on the backend being delivered. Switching to OpenGL is not automatically a speed improvement.

In CE 0.22's Cairo 3D camera, fixed-in-frame registration includes the current mobject family. `DecimalNumber.set_value()` rebuilds glyph children, and a `Transform` between different captions can change the family too. Newly created glyphs may then be projected into 3D instead of staying on the screen. For a changing fixed-screen number, remove its old family with `self.camera.remove_fixed_in_frame_mobjects(number)`, update its value and position, then register its new family with `self.camera.add_fixed_in_frame_mobjects(number)`. For caption changes, fade between separately registered text objects instead of morphing their glyph families. Verify intermediate video frames; a correct static final frame can conceal the problem. This behavior was reproduced and corrected in the Lorenz test on Cairo; do not assume the same registration mechanics for another renderer.

## Performance

Measure a representative low-quality render before optimizing. Common costs are reconstructing objects in every updater, LaTeX compilation, excessive graph samples, large surface meshes, high frame rate/resolution, and encoding. Precompute invariant numerical data. Reuse vector objects and update their points when possible. Keep ordinary caching during iteration; disable it only to diagnose cache problems.

Timing: `pause(d)` is `wait(d, frozen_frame=True)` and does not run updaters. `wait()` can freeze when a mobject updater has no `dt` argument. Time-based updaters, scene updaters, `always_update_mobjects` or a stop condition can keep it live. Use `self.wait(d, frozen_frame=False)` when required. `wait_until(cond, max_time=60)` waits for a condition.

Split a long production into scenes and use `next_section()` when editorial handoffs are needed. `next_section(name, skip_animations=True)` fast-forwards finished sections during iteration, and `--save_sections` writes one clip per section. Preserve compatible resolution, fps, colors, and sound settings across concatenated clips. Avoid parallel writes into the same TeX/media/output locations.

## Sound and optional ecosystem integrations

For local audio, the public `add_sound` and `add_subcaption` methods provide timeline attachment. Verify actual duration and final synchronization. For requested narrated lessons, consult the current [Manim Voiceover documentation](https://voiceover.manim.community/) and test compatibility with the project's CE release before adding it. Upstream's voiceover guide is an entry point, not evidence that every provider or plugin has been tested against 0.22.1. See [the sound guide](sound.md) for a tested local WAV workflow.

Likewise, presentation plugins such as slides integrations have independent version constraints. Inspect their current documentation only when that workflow is requested. Keep optional dependencies out of the core runtime until needed.

Sources: [3D scenes](https://docs.manim.community/en/stable/reference/manim.scene.three_d_scene.ThreeDScene.html), [moving camera](https://docs.manim.community/en/stable/reference/manim.scene.moving_camera_scene.MovingCameraScene.html), [voiceover guide](https://docs.manim.community/en/stable/guides/add_voiceovers.html).
