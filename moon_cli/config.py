import platform
from pathlib import Path

MOON_HOME = Path.home() / ".moon"
VENV_DIR = MOON_HOME / ".venv"
MODELS_DIR = MOON_HOME / "models"

IS_WINDOWS = platform.system() == "Windows"
VENV_PYTHON = VENV_DIR / "Scripts" / "python.exe" if IS_WINDOWS else VENV_DIR / "bin" / "python"

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
MODEL_FILE = MODELS_DIR / "kokoro-v1.0.onnx"
VOICES_FILE = MODELS_DIR / "voices-v1.0.bin"

VENV_DEPS = ["kokoro-onnx", "onnxruntime", "soundfile"]

SKILLS_DIR = Path.home() / ".claude" / "skills"
SKILL_NAME = "demo-video"

DEFAULT_VOICE = "af_bella"
DEFAULT_SPEED = 1.0
DEFAULT_VIEWPORT = (1280, 720)
DEFAULT_PAUSE_MS = 1500
