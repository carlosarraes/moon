# TTS Generation & Video Merge Reference

## Generate Voiceover and Build Combined Audio

Generate all narration clips and combine them into a single WAV file with silence gaps. Each clip is placed at its exact position in the audio timeline. Adjust the `steps` list with your actual narration text and pause durations.

```bash
~/.moon/.venv/bin/python << 'PYEOF'
import numpy as np
from kokoro_onnx import Kokoro
import soundfile as sf
import os

model = os.path.expanduser('~/.moon/models/kokoro-v1.0.onnx')
voices = os.path.expanduser('~/.moon/models/voices-v1.0.bin')
kokoro = Kokoro(model, voices)

# Each step: (screenshot path, narration text, pause after narration in seconds)
# Narration should tell the story of a user completing a task, not describing UI elements.
steps = [
    ('/tmp/moon-frame-0.png', 'Here is the dashboard. Let me filter it down to just last month\'s sales.', 1.5),
    ('/tmp/moon-frame-1.png', 'I\'ll open the filter panel and type in my search term.', 1.0),
    ('/tmp/moon-frame-2.png', 'And there we go — the results are now filtered to show exactly what I need.', 2.0),
]

sr = 24000  # Kokoro sample rate
full_audio = np.array([], dtype=np.float32)
frame_durations = []  # seconds each screenshot should display

for i, (img, text, extra_pause) in enumerate(steps):
    samples, sample_rate = kokoro.create(text, voice='af_bella', speed=1.0, lang='en-us')
    clip_dur = len(samples) / sample_rate
    frame_dur = clip_dur + extra_pause
    frame_durations.append(frame_dur)

    # Append narration + silence gap
    silence = np.zeros(int(extra_pause * sr), dtype=np.float32)
    full_audio = np.concatenate([full_audio, samples, silence])

    print(f'frame {i}: narration={clip_dur:.1f}s + pause={extra_pause}s = {frame_dur:.1f}s')

total_dur = sum(frame_durations)
print(f'\nTotal duration: {total_dur:.1f}s')

# Save combined audio
sf.write('/tmp/moon-combined-audio.wav', full_audio, sr)

# Write ffmpeg concat file — each screenshot shows for its narration duration
with open('/tmp/moon-frames.txt', 'w') as f:
    for i, (img, _, _) in enumerate(steps):
        f.write(f"file '{img}'\n")
        f.write(f"duration {frame_durations[i]:.3f}\n")
    # ffmpeg concat requires the last file repeated without duration
    f.write(f"file '{steps[-1][0]}'\n")

print('Wrote /tmp/moon-frames.txt and /tmp/moon-combined-audio.wav')
PYEOF
```

## Create the Video

Merge the screenshot slideshow with the combined audio:

```bash
ffmpeg -f concat -safe 0 -i /tmp/moon-frames.txt \
  -i /tmp/moon-combined-audio.wav \
  -vf "fps=10" \
  -c:v libx264 -preset fast -crf 22 -pix_fmt yuv420p \
  -c:a aac -b:a 192k \
  -movflags +faststart \
  -shortest \
  -y ~/Desktop/demo-output.mp4
```

This produces a perfectly synced video because:
- Each screenshot displays for exactly `narration_duration + pause` seconds (via the concat file)
- The audio track has the same total duration (narration clips + silence gaps)
- `-shortest` ensures they end together

## Available Voices

**American English:**
- Female: `af_bella`, `af_heart`, `af_sarah`, `af_nicole`, `af_emma`, `af_jessica`, `af_kate`, `af_lily`, `af_lucy`, `af_luna`, `af_maya`
- Male: `am_adam`, `am_henry`, `am_jack`, `am_michael`, `am_oliver`, `am_ryan`, `am_tom`, `am_alex`, `am_benjamin`

**British English:**
- Female: `bf_emma`, `bf_isabella`, `bf_mia`, `bf_olivia`
- Male: `bm_daniel`, `bm_george`, `bm_lewis`, `bm_thomas`

List all voices programmatically:
```python
print(kokoro.get_voices())
```

## ffmpeg Flags Explained

| Flag | Purpose |
|------|---------|
| `-f concat -safe 0` | Read input from a concat file (list of images + durations) |
| `-vf "fps=10"` | Output at 10fps (smooth enough for a slideshow) |
| `-c:v libx264 -preset fast -crf 22` | H.264 video, fast encoding, good quality |
| `-pix_fmt yuv420p` | Ensures compatibility with all players |
| `-c:a aac -b:a 192k` | AAC audio at 192kbps |
| `-movflags +faststart` | Enable streaming playback |
| `-shortest` | End when the shorter stream ends (safety trim) |
| `-y` | Overwrite output without prompting |
