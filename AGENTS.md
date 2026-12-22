# Working on this repository

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the layout, the checks and the rules. To make a film, use the skill in `plugins/manim-agent/skills/manim/SKILL.md` instead.

- The scripts run from an installed plugin, from `~/.manim-agent/app` and from a wheel. Keep them standard library only until they reach a private environment.
- Never commit rendered media, models, caches, local agent settings or absolute home paths.
