# Changelog

## 0.7.0

- Films are built in four layers: words, voice, picture, sound. Each uses only the ones before it, and `status PROJECT` shows how far a film has come.
- The voice layer gives the exact time of every word and pause, and aims for 3Blue1Brown's share of silence. `self.on("line", "word")` starts an animation on a word.
- The picture layer logs everything it shows. `shows=` adds what an event stands for.
- The sound layer is new: `manim-agent sound` lists the log beside the narration, and `sound.toml` holds the decisions, each with a reason. Mixing takes seconds and never renders the picture again.
- The harmony follows the meaning: down, up or round, tense, bright or open, or your own chords.
- `accompaniment_density` sets how much of what happens gets music.

## 0.6.0

- The piano plays only the moments that matter, four or five a minute. A scene names them with `chord=True`. Otherwise the largest are chosen.
- Thirty jazz progressions with over 25 chords, voiced lower and fuller, with nothing above B4. A movement plays a progression and lands with it.
- Nothing is struck before a fade to black, and the sound fades out with the picture.

## 0.5.0

- The jazz piano now plays the picture instead of the pauses. A chord lands when a shape arrives, builds as items appear, moves with a movement and resolves at the end. A still picture gets no notes.
- `self.mark` tells it what an updater does, and `quiet=True` keeps an animation unheard.

## 0.4.0

- Two modes, recorded in `film.toml`. `faithful` retells one piece for the ear and the eye, keeping its points, order, punchlines and figures. `melting-pot` builds one argument from many sources.
- `new --source` captures a page in reading order, and `look` turns its images and animations into pictures to open. A faithful film starts from an outline of the source's points.
- `check` shows which points a faithful film tells. For a melting pot it traces every claim, and a final render waits until none is loose.
- A soft, synthesized jazz piano accompanies the narration by default. Set `accompaniment = "none"` under `[sound]` to turn it off.
- Setup checks its requirements before changing anything, always builds for Apple silicon on an M-series Mac, and proves itself with a real render. `doctor` does the same.
- Pauses have names, with lengths measured in the sound of 21 lessons. A line without a pause now gets 0.85 seconds instead of 0.5. `voice` prints the pace.
- Brighter colours, measured from twelve 3Blue1Brown videos, by role in `film_tools` and in a new `[palette]` table. The example films use them.
- Videos are converted and tagged as BT.709, so players show the colours that were drawn. Render scenes again before `finish`.
- `references/colour.md`: the measurements, and rules for fills, dimming, glows and colour blindness.

## 0.3.0

- Renamed from Manim Community plugin to Manim Agent, with one `manim-agent` command.
- `setup` builds a private runtime in `~/.manim-agent` and registers the plugin with Claude Code and Codex.
- `config.toml` for language, tone, fonts, voice, music, resolution and output folder, with overrides for each film.
- Bring your own local speech model, or make a silent film.
- Narration is written in `script.toml` and measured. Animations are anchored to spoken lines.
- Scenes render side by side. `finish` joins them, levels the sound and writes subtitles.
- Drafts replace each other and are deleted when a film is finished.
- New narrated template and a complete seven-chapter example.

Versions 0.1.0 to 0.2.3 were local releases. Their sources are in the tags.
