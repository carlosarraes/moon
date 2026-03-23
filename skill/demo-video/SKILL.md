---
name: demo-video
description: Create automated feature demo videos with AI voiceover using agent-browser and Kokoro TTS. Use this skill whenever the user asks for a demo video, feature walkthrough, Loom-style recording, screen recording with narration, or wants to showcase a feature to stakeholders. Also trigger when the user says things like "record a demo", "make a video of this feature", "show how this works", "create a walkthrough", "I need a Loom", or "demo this for the team". This skill handles the full pipeline — browser recording, text-to-speech, and video merging. When in doubt about whether to use it, use it.
allowed-tools: Bash(agent-browser:*,ffmpeg:*,~/.moon/.venv/bin/python:*)
---

# Demo Video

Record browser interactions with natural AI voiceover → output a ready-to-share MP4. Zero human intervention.

## Prerequisites

Verify moon is set up before starting:
```bash
test -f ~/.moon/models/kokoro-v1.0.onnx && echo "OK" || echo "Run: moon init"
```

## Workflow

### 1. Understand the Feature

Read the feature context — PR diff, recent commits, ticket, or user's explanation. Identify:
- The URL to demo
- Key interactions (clicks, form fills, navigations)
- What the viewer needs to understand

### 2. Explore the Page

```bash
agent-browser open <url>
agent-browser set viewport 1280 720
agent-browser snapshot
agent-browser screenshot /tmp/moon-explore.png
```

Read the snapshot output to identify `@ref` selectors for interactive elements.

### 3. Plan the Demo

Before recording, mentally plan your steps using this structure:

```yaml
steps:
  - narration: "Welcome to the new dashboard. Let me show you the filtering feature."
    actions: [wait: 2000]

  - narration: "First, click the filter icon in the top right."
    actions: [click: "@e15", wait: 1500]

  - narration: "Now we type in the search term."
    actions: [type: ["@e22", "quarterly report"], wait: 1500]
```

**Narration tips:**
- Conversational tone — like explaining to a colleague
- 1-2 sentences per step
- Start with an intro, end with a summary
- Focus on what matters, don't describe every pixel

### 4. Record the Browser

Start recording, then execute all steps in a **single bash command** to track timestamps precisely:

```bash
agent-browser record start /tmp/moon-demo.webm <url>
```

```bash
START=$(date +%s%3N)

# Step 0: intro (~12 words → wait 5300ms)
agent-browser wait 5300

# Step 1: click action
T1=$(( $(date +%s%3N) - START ))
echo "step1_start: ${T1}ms"
agent-browser click "@e15"
agent-browser wait 4500

# Step 2: type text
T2=$(( $(date +%s%3N) - START ))
echo "step2_start: ${T2}ms"
agent-browser type "@e22" "some text"
agent-browser wait 3700

TOTAL=$(( $(date +%s%3N) - START ))
echo "total_duration: ${TOTAL}ms"
```

```bash
agent-browser record stop
```

**Pacing formula:** `wait_ms = (word_count / 2.5 + 0.5) * 1000`

**Critical rules:**
- Use `type "<selector>" "<text>"` for typing — NOT `keyboard type` (CDP errors)
- Use `@ref` selectors from snapshot, not CSS selectors
- Call `record stop` immediately after the last wait — extra delay adds dead time
- After navigating to a new page, take a fresh `snapshot` before interacting (old refs are stale)

### 5. Generate Voiceover

Read `references/tts-and-merge.md` for the exact TTS Python snippet and ffmpeg merge template.

Generate all WAV files in one Python call using `~/.moon/.venv/bin/python`, then merge with ffmpeg using `adelay` to place each audio clip at its recorded timestamp.

**Always pass `-t <seconds>` to ffmpeg** to trim the video to actual demo duration. Calculate as: `(last_step_start_ms + last_narration_duration_ms + 500) / 1000.0`

### 6. Cleanup

```bash
rm /tmp/moon-demo.webm /tmp/moon-audio-*.wav /tmp/moon-explore.png
```

Report the output file path and duration to the user.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Selector not found | Run `agent-browser snapshot` to refresh refs after navigation |
| `keyboard type` fails | Use `agent-browser type "<selector>" "<text>"` instead |
| Audio out of sync | adelay values must match step START times, not action end times |
| Dead time at video end | Always pass `-t <seconds>` to ffmpeg to trim |
| Video too fast | Use `word_count / 2.0 + 1.0` for slower pacing |
| Short phrases sound choppy | Pad with filler words: "Here we go" → "And now, here we go" |
| amix volume too low | Use `normalize=0` to disable auto-normalization |
