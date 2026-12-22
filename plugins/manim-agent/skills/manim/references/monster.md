# Optional voice effects

Use a dry spoken take. The [local processor](../scripts/monster.py) uses the [bass narrator](../scripts/narrate.py) for text and can process a supplied WAV, AIFF or FLAC recording directly. No reference performance or music is mixed in. Keep plain bass as the default for explanations.

Install the effects once with `manim-agent setup --effects`. Write drafts inside the film’s project folder.

```sh
~/.manim-agent/render/.venv/bin/python ~/.manim-agent/app/skills/manim/scripts/monster.py --text "You think the voice comes from the blade." --preset daemon --out whisper.wav
~/.manim-agent/render/.venv/bin/python ~/.manim-agent/app/skills/manim/scripts/monster.py --text-file lines.txt --preset iron --out iron.wav
~/.manim-agent/render/.venv/bin/python ~/.manim-agent/app/skills/manim/scripts/monster.py dry.wav --preset possession --turn 1.5 8 --out transformation.wav
```

- **daemon** combines separate low, rough and airy resyntheses with a quieter whisper. A delayed answer around 796 ms recedes under the next word. Leave room at the end of each phrase.
- **iron** gives the delivery a hard metallic edge using short reflections spaced about 19 milliseconds apart.
- **possession** gradually turns a human recording into the daemon. Use `--turn START END` in seconds to set the transition. Lower `--wet` from 1 toward 0 for more of the source.
- **Text mode** reads English, defaults to speed 0.80 and leaves a pause between lines. Keep long passages in a UTF-8 text file. For a precise script, first make a timed dry WAV with [narrate.py](../scripts/narrate.py) and then process it.

The result is a 48 kHz stereo WAV. The default 24-bit master keeps 2.4 seconds of extra space for the tail. For a Manim scene, preserve the dry recording, leave a gap before the next cue, and render to a fresh `voice/<SceneClass>.wav` using `--timed`. That mode writes a 16-bit stereo file at the original duration. Apply it only to the vocal. Leave musical pitches and effects on separate tracks. Listen to the end of each line and the mono fold-down.

The effects run in their own environment at `~/.manim-agent/effects`. The [DSP module](../scripts/monster_dsp.py) is local and needs no network. Text input also needs the [bass guide setup](sound.md). The helper refuses existing output paths. For natural breaths use real performance pauses or a short take with a JSON recipe, for example `{"preset":"daemon","events":[[1.2,0.28,-38,"in"]]}`. Each breath has a start time, duration, level in dB and direction. Put it in an actual gap.
