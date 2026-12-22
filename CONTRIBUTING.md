# Contributing

```
plugins/manim-agent/            the plugin that every agent installs
  skills/manim/SKILL.md         what the agent reads first
  skills/manim/references/      teaching, sound and Manim guides, read when needed
  skills/manim/scripts/         the manim-agent command (agent.py) and its tools
  skills/manim/assets/          default settings, narrated template, example films
  skills/manim/requirements/    pinned versions of the three private environments
src/manim_agent/                a thin wrapper, so uvx can run the same command
tests/  examples/               tests, and two larger scenes
```

Work on a checkout without touching your own setup:

```sh
export MANIM_AGENT_HOME=/tmp/manim-agent-dev
uv run --no-project --python 3.12 plugins/manim-agent/skills/manim/scripts/agent.py setup --client none --no-link
$MANIM_AGENT_HOME/render/.venv/bin/python -m unittest discover -s tests
uvx ruff check .
```

Before a pull request, render something you changed and look at its contact sheet. For a release, change the version in the four manifests and `pyproject.toml` (a test compares them), and add a line to `CHANGELOG.md`.

Please keep these rules:

- Setup changes nothing before the user agrees to its plan.
- Drafts stay in a project's `.work`. Only `finish` writes to the output folder.
- Taste belongs in `config.toml`. Do not hard-code a voice, font or tone.
- Do not copy footage, scripts, voices or music from the creators we study.
- Never commit a captured source, its images or a film made from someone else's text. They stay in the project folder.
