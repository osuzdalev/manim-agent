# Sound that explains

Keep the voice in front, and give every sound a reason in the picture. **No drums, percussion, click tracks, recurring pulse, loops or driving rhythm, and no music that only fills a silence.** If the subject itself is sound, isolate that demonstration and label it.

## The last layer

Sound is decided when everything else is finished. `manim-agent sound PROJECT` prints what it has to work with: each event on screen with its exact time, size and direction, what the picture layer says it shows, the writer’s `sense` of the line, and the words being spoken. It mixes in seconds and never renders the picture again, so try things.

Write the decisions in `sound.toml`:

```toml
[ThreeThings]
moments = [
  { at = "so+1.7", feel = "plain", way = "down", why = "building time collapses" },
  { at = "controls+7.1", feel = "tense", way = "up", why = "a flood of code outruns the reader" },
  { at = "pace+0.7", feel = "bright", way = "up", why = "checks keep up at last" },
]
```

**Start from `why`.** What should the viewer feel happen here? If nothing comes to mind, the moment does not need music. Then let the harmony say the same thing:

| What is said and shown | How it goes |
| --- | --- |
| Something shrinks, slows, fails or falls away | `way = "down"`: every chord lower than the last, bass and top note alike |
| Something grows, speeds up, piles up or wins | `way = "up"` |
| Something goes round, repeats or returns | `way = "circle"`: up, over the top and home again |
| A problem, an obstacle, a flaw, a wrong answer | `feel = "tense"`: minor and dissonant, low |
| A way out, a proof, the answer | `feel = "bright"`: major, higher |
| Something is asked or left hanging | `feel = "open"`: unresolved. The next decision releases it |

These are starting points, and scenes mean more than this. A counter-argument may begin bright and end tense. A joke may land on the wrong chord. When nothing ready-made fits, write the progression yourself: `chords = "E.m9 Eb.9#11 D.maj9"`. Combine freely, for example a tense climb for growth that runs out of control.

- **Name what carries the story**, often four to eight moments a minute. The largest other events fill in with a lighter hand and keep the last feeling, until `accompaniment_density` (half of everything that happens) is reached. `fill = 0` in a scene leaves only what you named, `fill = 0.8` makes it busier.
- **A movement plays its progression and lands with it.** Something that simply arrives gets one full chord. If it gathers piece by piece, the chord gathers with it from the bass up.
- **It is low and full.** Six notes in two hands, about forty chords, nothing above B4. For more richness go down or inwards, never up.
- **It leaves with the picture.** Nothing is struck in the last second and a half before a fade to black, and what still rings fades out with the image. Leave the film’s last chord three seconds or more.
- **`rests = [[12.0, 18.5]]`** in a scene keeps a stretch silent, in seconds.

The level is about 15 dB below the voice, and 30% softer while the narrator speaks.

```toml
[sound]
accompaniment = "jazz piano"      # "none" keeps only the scene's own chords
accompaniment_level = -15         # dB relative to the voice
accompaniment_dip = 0.3           # 30% softer while the narrator speaks
accompaniment_density = 0.5       # share of the events that get music
```

`music = "none"` removes both layers. Change the level by 2 or 3 dB at a time. You cannot hear the result, so say that the user has to judge it, and offer the settings.

Sanderson keeps the explanation itself free of music in the linear algebra and calculus series, and plays it 27–34 dB under the voice in others ([measured](transcript-study.md)). The default is more present than either, and earns it by following the picture.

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

- A project needs no network service or model for the instrumental render. Put a synchronized recording in `voice/<SceneClass>.wav` beside the scene, mono 16-bit PCM, preferably 24 or 48 kHz. Include leading and interior silence. The helper uses this track when present and rejects a recording longer than the cue sheet. It never records the user.
- Set `FILM_AUDIO=score` for the instrumental or demonstration-only track, or `FILM_AUDIO=0` for a completely silent render. The separate subtitle file is retained. In PowerShell, set the variable with `$env:FILM_AUDIO = "score"` for the current process.
- Normalize and edit a recording before the mix. Start very quietly under the voice. Listen on speakers and headphones when available. Duck or remove a cue that covers consonants or a crucial step.
- Check the export, including the first syllable, a quiet gap, every important onset, the loudest chord, mono compatibility and the tail. Compare the decoded audio with the video clock. For dense lessons, more silence is often better: rest the piano there. Meter readings flag possible faults. They do not prove intelligibility, absence of distraction or a good musical choice.

For an original narration, follow [the writing and timing guide](narration.md). Respect the user’s recording and voice preferences. Do not use paid services, upload recordings or imitate a particular speaker without an appropriate request.

## The local narrator

`manim-agent voice PROJECT` reads `script.toml` with the voice in the user’s settings, writes one cue sheet per scene and prints when each line starts. Only changed lines are read again. The recording stays in the project’s `.work` folder and is rebuilt when needed.

- **`bass`**, the default, combines three built-in Kokoro styles and generates a lower pitch contour in a private inference session. A small resonance shift, gentle compression and presence EQ give the voice weight while preserving consonants. Model files stay unchanged, and no sample of a real person is used. Start at speed 0.96.
- **Any Kokoro English voice** works by name, for example `af_heart` or `bm_george`.
- **Another local model** works through `engine = "command"`: any program that writes a 16-bit WAV. It receives `{text}`, `{out}` and `{speed}`.
- **`engine = "none"`** makes a silent film, timed for reading.
- **A person’s own take** goes in `voice/<Scene>.wav` and wins over the generated one. It must follow the cue sheet.

Let the voice settle at a question, and give the viewer the time needed to see the answer. Preserve the release of each spoken number before a demonstration. Listen for punctuation, mathematical pronunciation and meaningful pauses. Respell a misread term with `say`. Keep music and waveforms separate from the voice processing, especially when pitches are part of the lesson.

The five short films use hand-timed cue sheets instead of `script.toml`. To voice one, run [narrate.py](../scripts/narrate.py) on its JSON file with `~/.manim-agent/voice/.venv/bin/python`.

The model is [Kokoro v1.0 ONNX](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0), downloaded by setup and checked against two SHA-256 digests. Nothing is sent to a speech service.
