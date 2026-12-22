# Changelog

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
