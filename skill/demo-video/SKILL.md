---
name: demo-video
description: Create automated feature demo videos with AI voiceover using agent-browser and Kokoro TTS. Use this skill whenever the user asks for a demo video, feature walkthrough, Loom-style recording, screen recording with narration, or wants to showcase a feature to stakeholders. Also trigger when the user says things like "record a demo", "make a video of this feature", "show how this works", "create a walkthrough", "I need a Loom", or "demo this for the team". This skill handles the full pipeline — browser screenshots, text-to-speech, and video creation. When in doubt about whether to use it, use it.
allowed-tools: Bash(agent-browser:*,ffmpeg:*,~/.moon/.venv/bin/python:*,aerospace:*,python3:*)
---

# Demo Video

Capture browser interactions as screenshots, add natural AI voiceover, output a ready-to-share MP4. Audio and video are perfectly synced by construction — each screenshot displays for exactly the narration duration.

## Prerequisites

Verify moon is set up before starting:
```bash
test -f ~/.moon/models/kokoro-v1.0.onnx && echo "OK" || echo "Run: cd /path/to/moon && uv run moon init && uv run moon skill add"
```

## Environment Setup

### macOS: Headed mode required

Chrome's screencast API captures zero frames in headless mode on macOS. Always open the browser with `AGENT_BROWSER_HEADED=1`:
```bash
AGENT_BROWSER_HEADED=1 agent-browser open <url>
```

### Tiling window managers (Aerospace, yabai, etc.)

Tiling WMs will resize the browser window and break the viewport. For Aerospace, add a float rule so "Google Chrome for Testing" isn't tiled:

```bash
# Check if rule already exists
grep -q "Google Chrome for Testing" ~/.config/aerospace/aerospace.toml 2>/dev/null
if [ $? -ne 0 ]; then
  cat >> ~/.config/aerospace/aerospace.toml << 'EOF'

[[on-window-detected]]
if.app-name-regex-substring = 'Google Chrome for Testing'
run = 'layout floating'
EOF
  aerospace reload-config
  echo "Added floating rule for Chrome for Testing"
fi
```

### Do NOT set viewport

Never call `agent-browser set viewport`. Let the browser window use its natural size from the window manager. Setting viewport on Retina displays causes the content to render at the wrong size (CSS pixels ≠ device pixels), producing videos where the page only fills half the frame.

### Localhost auth (test mode)

For apps behind authentication on localhost, the backend should run with `ENVIRONMENT=test` (or equivalent). Seed localStorage after EVERY `agent-browser open` call — navigation clears it:

```bash
agent-browser eval "localStorage.setItem('key', JSON.stringify(mockData)); 'done'"
```

## Workflow

### 1. Understand the Feature

Read the feature context — PR diff, recent commits, ticket, or user's explanation. Identify:
- The URL to demo
- **The complete user task** — what does the user accomplish? (e.g., "copy a price from one proposition to another", not "open the copy price dialog")
- The steps a real user would take to complete that task
- **The payoff** — what's the visible proof it worked? (e.g., the copied price appearing in the target, a success toast, updated data on screen)

### 2. Explore the Page

```bash
AGENT_BROWSER_HEADED=1 agent-browser open <url>
agent-browser snapshot
```

Read the snapshot output to identify `@ref` selectors for interactive elements. Take a screenshot to verify the page looks correct:
```bash
agent-browser screenshot /tmp/moon-explore.png
```

### 3. Plan the Demo

**Think like a user, not a tour guide.** A demo should show someone accomplishing a real task from start to finish — not pointing at UI elements along the way. The viewer should walk away understanding what the feature *does*, not what the interface *looks like*.

#### Structure: Complete workflows, not UI states

Plan demos around **user goals**, not individual interactions. Every demo should follow this arc:

1. **Setup** — Brief context: where the user starts, what they want to accomplish
2. **Action** — The user performs the task (may be multiple steps)
3. **Payoff** — The visible result that proves the task succeeded

If a workflow involves opening a popup/modal/dropdown, the demo **must continue through** that UI to the end result. An open popup is not a feature — it's a step on the way to one. The screenshot that matters is the one showing the outcome (the price was copied, the comment was posted, the filter was applied).

#### Planning format

Plan each step as a pair: **narration** (what the voice says) + **actions** (what happens on screen). Actions execute BEFORE the screenshot is taken.

```yaml
goal: "Show how a user copies a price from a proposition"
steps:
  - screenshot: "starting-page"
    narration: "I'm on the proposition detail page. Let's copy one of these prices."
    actions: []  # establish starting context

  - screenshot: "copy-dialog-with-selection"
    narration: "I'll click the copy price button and select the target proposition."
    actions: [click: "@e12", wait: 1000, click: "@e18", wait: 500]

  - screenshot: "price-copied-confirmation"
    narration: "The price has been copied over. You can see it now appears in the target proposition."
    actions: [click: "@e25", wait: 1500]  # confirm/submit the copy

  - screenshot: "final-result"
    narration: "And here's the target proposition with the copied price in place. That's all it takes."
    actions: [click: "@e30", wait: 1000]  # navigate to show the result
```

Notice how the demo doesn't stop at the popup — it goes through it, submits, and shows the result. The popup is a means, not the end.

#### Narration tips
- Conversational tone — like explaining to a colleague over a screen share
- 1-2 sentences per step
- Narrate the **user's intent and outcome**, not the UI mechanics ("Let's copy this price" not "Here is the copy price modal")
- Intermediate UI (modals, dropdowns, confirmation dialogs) should be narrated quickly and combined with the action that follows — don't dedicate an entire step just to show a popup sitting there
- Start with brief context, end by showing the result
- Avoid referencing specific product names from test data (e.g., "Supabase") — use generic descriptions

#### Common mistake: stopping at the popup

Bad — stops at intermediate UI:
```yaml
- narration: "I clicked copy price. Here is the copy price dialog."
  # ← video ends here or moves to a different feature
```

Good — completes the workflow:
```yaml
- narration: "I'll copy this price to the other proposition."
  actions: [click copy, select target, confirm]
- narration: "Done — the price now appears in the target."
  actions: [navigate to target to show result]
```

If you find yourself planning a screenshot whose only purpose is to show an open modal/popup/dropdown with nothing filled in, combine it with the next step instead. The viewer doesn't need to admire the empty popup — they need to see the task getting done.

### 4. Capture Screenshots

Execute each step's actions, then take a screenshot. This is not a screen recording — you capture discrete states.

```bash
# Step 0: page as-is (intro)
agent-browser screenshot /tmp/moon-frame-0.png

# Step 1: perform action, then capture result
agent-browser click "@e12"
agent-browser wait 1500
agent-browser snapshot  # refresh refs after DOM change
agent-browser screenshot /tmp/moon-frame-1.png

# Step 2: type, then capture
agent-browser type "@e22" "my comment"
agent-browser wait 500
agent-browser screenshot /tmp/moon-frame-2.png
```

**Critical rules:**
- Use `type "<selector>" "<text>"` for typing — NOT `keyboard type` (CDP errors)
- Use `@ref` selectors from snapshot, not CSS selectors
- After any action that changes the DOM (click, navigation), run `agent-browser snapshot` to get fresh refs before the next interaction
- After navigation to a new URL, re-seed localStorage for auth

### 5. Generate Video with Synced Voiceover

Read `references/tts-and-merge.md` for the exact Python snippet and ffmpeg template.

The approach: build a **single combined audio track** in Python with narration clips placed at exact positions (separated by silence), then create a slideshow video where each frame displays for exactly the duration of its narration + a pause. Audio and video are the same length by construction — no timestamp syncing needed.

### 6. Cleanup

```bash
rm /tmp/moon-frame-*.png /tmp/moon-combined-audio.wav /tmp/moon-frames.txt /tmp/moon-explore.png
```

Report the output file path and duration to the user.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Zero frames captured / ffmpeg fails | Use `AGENT_BROWSER_HEADED=1` — headless can't screencast on macOS |
| Page only fills half the browser | Don't call `set viewport`. Remove any viewport override |
| Two browser windows appear | `record start` creates an `about:blank` window. Close it: `aerospace close --window-id <id>` |
| Selector not found | Run `agent-browser snapshot` to refresh refs after DOM changes |
| `keyboard type` fails | Use `agent-browser type "<selector>" "<text>"` instead |
| Short phrases sound choppy | Pad with filler words: "Here we go" → "And now, here we go" |
| Auth lost after navigation | Re-seed localStorage after every `agent-browser open` call |
