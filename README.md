<div align="center">

<img src="plugins/manim-agent/assets/logo.svg" alt="Manim Agent logo" width="110">

# Manim Agent

**Ask a question. Get a video that explains it.**

Manim Agent gives your coding agent the skills and tools to make 3Blue1Brown-style films.<br />
It writes the lesson, reads it aloud, animates every line, checks its own frames, and hands you one MP4.

[![Checks](https://img.shields.io/github/actions/workflow/status/osuzdalev/manim-agent/checks.yml?style=flat-square&label=checks)](https://github.com/osuzdalev/manim-agent/actions)
[![Release](https://img.shields.io/github/v/release/osuzdalev/manim-agent?style=flat-square)](https://github.com/osuzdalev/manim-agent/releases)
[![MIT license](https://img.shields.io/badge/license-MIT-f4c430?style=flat-square)](LICENSE)

<img src="docs/hero.gif" alt="A pile of code changes grows in front of a reviewer while a chart shows opened changes pulling away from reviewed ones." width="760">

<sub>From <a href="https://github.com/osuzdalev/manim-agent/releases/latest">a six-minute film</a> made by asking an agent to explain an article.</sub>

</div>

## Get started

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and Claude Code, Codex or another agent that reads skills. Run:

```sh
uvx --from git+https://github.com/osuzdalev/manim-agent manim-agent setup
```

Setup shows its plan and waits for your yes. Then restart your agent and ask:

> Make a two-minute video on why odd numbers add up to squares.

Or hand it something to work from:

> Turn this article into a film. Keep its argument and its figures: https://…
>
> Here are four sources that disagree. Make one film that settles it.

Prefer to start from your agent? Install the plugin, and it will offer to run setup:

```sh
claude plugin marketplace add osuzdalev/manim-agent && claude plugin install manim-agent@manim-agent
codex plugin marketplace add osuzdalev/manim-agent && codex plugin add manim-agent@manim-agent
```

On a Mac you need macOS 14 or newer and [Homebrew](https://brew.sh), which setup uses to install Cairo. Formulas work out of the box with Typst. For LaTeX formulas, install [MacTeX](https://www.tug.org/mactex/) or another [LaTeX](https://docs.manim.community/en/stable/installation/uv.html).

## What your agent gets

- **Two modes.** *Faithful* retells one piece for the ear and the eye, keeping its points, order, punchlines and figures. *Melting pot* builds one argument from many sources and traces every claim back.
- **A way to teach.** Notes on how 3Blue1Brown and the Summer of Math Exposition winners build an explanation.
- **Four layers.** Words, voice, picture, sound, in that order. Each hands the next something exact: the time of every word and pause, then a log of everything on screen. Change the music in seconds without rendering again.
- **Eyes on its own work.** Every render comes with a contact sheet, a sound check and a warning when the picture runs late.
- **A jazz piano that follows the meaning.** Soft, original and synthesized. It goes down when something collapses, climbs when it speeds up, turns tense at a problem and bright at the way out.
- **Films to start from.** Five short films, a narrated template and a complete seven-chapter one.

<img src="docs/stills.jpg" alt="Four stills: a timeline of project stages, a review queue, a loop of documents, and a control chart." width="760">

## Make it yours

Your settings are in `~/.manim-agent/config.toml`:

```toml
[style]
tone = "Playful, for curious teenagers"
title_font = "Charter"

[palette]
focus = "#FFEF00"     # the defaults are measured from 3Blue1Brown's videos

[voice]
engine = "kokoro"     # or "command" for your own local model, or "none"
name = "af_heart"     # the default is "bass", a deep British narrator

[sound]
accompaniment = "none"   # no jazz piano, only a scene's own chords

[output]
folder = "~/Desktop/Films"
```

The [full list](plugins/manim-agent/skills/manim/assets/config.toml) is short. Put the same tables in one film's `film.toml` to change only that film.

## No clutter

| Where | What |
| --- | --- |
| `~/Movies/Manim Agent` | Finished films and their subtitles, nothing else |
| `~/.manim-agent/projects` | The source of each film |
| `~/.manim-agent` | Manim, the voice model and your settings |

Each draft replaces the last one, and finishing a film deletes its drafts. `manim-agent status` shows what is there, `manim-agent clean` clears unfinished work, and `manim-agent uninstall` removes the runtime.

## Good to know

- Built and used on an Apple silicon Mac. The tests also run on Linux. Windows is untested. Intel Macs are untested too, and need `--no-voice`.
- Films render on your machine, and no speech service is used. Setup downloads about 350 MB of voice model and takes about 1 GB in all. Add `--no-voice` to skip the narrator.
- The built-in narrator speaks English. For another language, use the `command` engine.

## Contributing

Issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains the layout and the checks.

Built on [Manim Community Edition](https://www.manim.community/) and [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M). This is an independent project, not affiliated with Manim Community or 3Blue1Brown. [MIT](LICENSE), with [third-party notices](plugins/manim-agent/THIRD_PARTY_NOTICES.md).
