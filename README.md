# moon

Automated feature demo videos with AI voiceover. Record browser interactions, add natural narration, output MP4. Zero human intervention.

## Prerequisites

- [ffmpeg](https://ffmpeg.org/)
- [uv](https://docs.astral.sh/uv/)
- [agent-browser](https://www.npmjs.com/package/agent-browser) (`npm install -g agent-browser`)

## Setup

```bash
git clone <repo-url> && cd moon
uv sync
uv run moon init       # downloads TTS model (~340MB), creates venv
uv run moon skill add  # installs Claude Code skill
```

## Usage

Ask your agent:

> "Create a demo video of http://localhost:3000 showing the new filter feature"

The agent handles everything — explores the page, records the browser, generates voiceover, merges into MP4.
