# TTS Generation & Video Merge Reference

## Generate Voiceover with Kokoro TTS

Generate all narration WAVs in a single Python call. Replace the `narrations` list with your actual narration text.

```bash
~/.moon/.venv/bin/python -c "
from kokoro_onnx import Kokoro
import soundfile as sf
import os

model = os.path.expanduser('~/.moon/models/kokoro-v1.0.onnx')
voices = os.path.expanduser('~/.moon/models/voices-v1.0.bin')
kokoro = Kokoro(model, voices)

narrations = [
    'Welcome to the new dashboard. Let me show you the filtering feature.',
    'First, click the filter icon in the top right.',
    'Select the date range you want to filter by.',
]

for i, text in enumerate(narrations):
    samples, sr = kokoro.create(text, voice='af_bella', speed=1.0, lang='en-us')
    sf.write(f'/tmp/moon-audio-{i}.wav', samples, sr)
    duration_ms = int(len(samples) / sr * 1000)
    print(f'step {i}: {duration_ms}ms')
"
```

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

## Merge Video + Audio with ffmpeg

Use `adelay` to place each audio clip at the exact timestamp from your recording. Replace the adelay values with your logged timestamps and adjust the number of inputs.

```bash
ffmpeg -i /tmp/moon-demo.webm \
  -i /tmp/moon-audio-0.wav \
  -i /tmp/moon-audio-1.wav \
  -i /tmp/moon-audio-2.wav \
  -filter_complex "
    [1:a]adelay=0|0[a0];
    [2:a]adelay=5300|5300[a1];
    [3:a]adelay=9800|9800[a2];
    [a0][a1][a2]amix=inputs=3:duration=longest:normalize=0[aout]
  " \
  -map 0:v -map "[aout]" \
  -t 15.0 \
  -c:v libx264 -preset fast -crf 22 \
  -c:a aac -b:a 192k \
  -movflags +faststart \
  -y output.mp4
```

## ffmpeg Flags Explained

| Flag | Purpose |
|------|---------|
| `adelay=X\|X` | Delay audio by X milliseconds (both channels) |
| `amix=inputs=N:duration=longest:normalize=0` | Mix N audio tracks, keep longest, no auto-normalization |
| `-t <seconds>` | **Critical** — trim output to actual demo duration |
| `-c:v libx264 -preset fast -crf 22` | H.264 video, fast encoding, good quality |
| `-c:a aac -b:a 192k` | AAC audio at 192kbps |
| `-movflags +faststart` | Enable streaming playback |
| `-y` | Overwrite output without prompting |

## Calculating Trim Duration

```
trim_seconds = (last_step_start_ms + last_narration_duration_ms + 500) / 1000.0
```

The recording runs until `record stop` is called — any delay between your last action and the stop command adds dead footage. Always trim with `-t`.

## Scaling Audio Inputs

For N narration segments, the ffmpeg pattern scales like this:

- Inputs: `-i /tmp/moon-audio-0.wav` through `-i /tmp/moon-audio-{N-1}.wav`
- Filter: `[K:a]adelay=<timestamp>|<timestamp>[aK-1];` for each (K = input index starting at 1)
- Mix: `[a0][a1]...[aN-1]amix=inputs=N:duration=longest:normalize=0[aout]`
