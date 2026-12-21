# Sound that explains

Use this studio preference by default. Keep the voice in front. Leave room for thought. Use gentle event sounds, silence and, when it helps, a quiet introduction. **No drums, percussion, click tracks, recurring pulse, rhythmic accompaniment or energetic background loops.** A sequence of pitches must be timed to the concept. If the subject itself is periodic sound, isolate that demonstration and label it. Never add a backing beat.

## Listen to the references

- In [Sanderson’s SoME2 commentary at 12:23](https://www.youtube.com/watch?v=cDofhN-RJqg&t=743s), he explains the risk of music competing for attention during technical reasoning. His [about page](https://www.3blue1brown.com/about/) credits Vincent Rubinetti for most of the channel’s music and Sanderson for the piano music used in the linear algebra and calculus series. For context, see [the music Short](https://www.youtube.com/watch?v=tJM1wvycAXg) and [Rubinetti’s album](https://vincerubinetti.bandcamp.com/album/the-music-of-3blue1brown).
- Listen to the change in foreground at [0:42 in Fourier series](https://www.youtube.com/watch?v=r6sGWTCMz2k&t=42s) and [3:38 in neural networks](https://www.youtube.com/watch?v=aircAruvnKk&t=218s). The speaker yields the floor while the viewer follows an image. Background sound can continue through a speech gap. Leave the picture readable in silence too.
- **The main reference for effects** is Eric Severson’s [Secrets of the Fibonacci Tiles at 2:21](https://www.youtube.com/watch?v=Ct7oltmdJrM&t=141s), with music credited to Michael Severson. Compare [the smaller cases at 0:36](https://www.youtube.com/watch?v=Ct7oltmdJrM&t=36s). Warm electric-piano sounds become harmonically fuller as groups of tiles grow. The growing density of sound makes a relationship audible. This is a listening observation. Sanderson’s [mention of this puzzle](https://www.youtube.com/watch?v=F3Qixy-r_rQ&t=650s) concerns narrative.

Use the principle, compose fresh sounds and leave all reference recordings out of the project.

## Decide what should have a sound

Write down the one variable the ear should notice. If a cue does not help the viewer identify a change, relationship or arrival, omit it.

| Event | Audible relationship | Check |
| --- | --- | --- |
| A collection grows | Preserve the existing pitches and add one softly voiced chord tone. A major seventh or ninth can give the final chord warmth. | Keep perceived level similar. At large counts group the voices or cap them deliberately and explain the mapping. |
| Two paths have the same outcome | Reuse one quiet interval at either arrival. | Onsets meet the landing, even when travel times differ. |
| Two opposed operations | Give each a distinct interval or register. Let them coexist at the reunion. | Keep the distinction audible in mono and visible without sound. |
| A technical inference | Make room for the line or let the viewer work in silence. | No effect competes with the condition, number or last syllable. |
| Sound itself is the experiment | Generate the waveform and display from the same clock, without accompaniment or speech over the test. | A summed signal must reach each ear when acoustic interference is the subject. |

## Building the mix in CE

[PathsToTheMiddle](../assets/films/paths.py) uses the same event times for the notes and the visible rows. Listen at 51–59 s. Each reachable point contributes one simultaneous pitch. Five rows produce chords with one through five notes, independent of how many paths reach each point. The pitches span the stereo field softly in the same order as the points. There is no metronome. [EllipticMirror](../assets/films/mirror.py) uses a common arrival sound. [SunflowerTurns](../assets/films/sunflower.py) uses paired intervals. The [acoustics demonstration](../assets/films/beats.py) has no score under its pure tones.

Call `score.growing_chord(times, pitches)` with one onset in seconds and one new MIDI pitch for each visual event. The helper adds all pitches up to that event at once. It gently ends the previous voicing before the next onset, avoiding conflicts with the decay of shared notes. The [shared helper](../assets/films/film_tools.py) synthesizes original 48 kHz stereo samples with a gentle attack and a fading upper partial. It scales individual voices by the inverse square root of the number of pitches, leaving headroom. It writes one temporary PCM WAV and calls the public `Scene.add_sound` before the first animation. This also avoids losing a cue when CE skips a cached animation. For section renders, retime or omit the full-length track and recheck the complete movie.

- A plugin project needs no network service or model for the instrumental render. Put a synchronized recording in `voice/<SceneClass>.wav` beside the scene, mono 16-bit PCM, preferably 24 or 48 kHz. Include leading and interior silence. The helper uses this track when present and rejects a recording longer than the cue sheet. It never records the user.
- Set `FILM_AUDIO=score` for the instrumental or demonstration-only track, or `FILM_AUDIO=0` for a completely silent render. The separate subtitle file is retained. In PowerShell, set the variable with `$env:FILM_AUDIO = "score"` for the current process.
- Normalize and edit a recording before the mix. Start very quietly under the voice. Listen on speakers and headphones when available. Duck or remove a cue that covers consonants or a crucial step. For dense lessons, silence is often the best accompaniment.
- Check the export, including the first syllable, a quiet gap, every important onset, the loudest chord, mono compatibility and the tail. Compare the decoded audio with the video clock. Meter readings flag possible faults. They do not prove intelligibility, absence of distraction or a good musical choice.

For an original narration, follow [the writing and timing guide](narration.md). Respect the user’s recording and voice preferences. Do not use paid services, upload recordings or imitate a particular speaker without an appropriate request.

## Optional offline English narration

After drafting, listen to a timed read. If a local guide is appropriate, create the WAV before rendering. From a generated project with a timed JSON script, run the following.

```sh
uv run python tools/narrate.py PathsToTheMiddle.json
uv run python tools/studio.py render paths.py PathsToTheMiddle
```

The [narration tool](../scripts/narrate.py) defaults to `--voice bass`. It combines three built-in voice styles and generates a lower pitch contour in a private inference session. A small resonance shift, gentle compression and presence EQ give the voice weight while preserving consonants. Model files stay unchanged. For the previous guide voice, use `--voice af_heart`. Explicit stock English voices still use the standard synthesizer.

For the bass preset, start at the default speed of 0.96. Let the voice settle at a question, and give the viewer the time needed to see the answer. Preserve the release of each spoken number before a demonstration. Check a small speaker as well as a fuller-range system when possible. Keep music and waveforms separate from the voice processing, especially when pitches are part of the lesson. Reference recordings are for listening only. The preset uses no samples of a real narrator supplied by a user or extracted from a video.

The reader creates a mono WAV and a JSON log of the actual line timings. It leaves space for bracketed sound descriptions. A line that cannot fit comfortably raises an error before a track is written. Rewrite the line or extend the action. The script refuses to replace a prior take. To audition a second one, use a separate directory, e.g. `--out alternate`. Listen for punctuation, mathematical pronunciation and meaningful pauses, then retain the intended take. Supply a personal recording directly if preferred.

This Mac has a separate local runtime under `~/.local/share/manim-studio/narration`. The project and the plugin stay usable without it. On another machine the optional dependencies are Python 3.12 with `kokoro-onnx==0.6.1`, `onnx==1.20.1`, `onnxruntime==1.32.0` and `scipy==1.18.1` in a separate environment, plus [Kokoro v1.0 ONNX and the matching stock voices](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0). Use `kokoro-v1.0.onnx` and `voices-v1.0.bin`. The reader verifies both file digests. It can use the separate interpreter under that directory’s `.venv` or run directly with the optional interpreter and `--models DIRECTORY`. The plugin package carries no models and the helper makes no network requests.
