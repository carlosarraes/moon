import shutil
import subprocess
import sys

import click

from moon_cli.config import (
    MODELS_DIR,
    MODEL_FILE,
    MODEL_URL,
    MOON_HOME,
    SKILL_NAME,
    SKILLS_DIR,
    VENV_DEPS,
    VENV_DIR,
    VENV_PYTHON,
    VOICES_FILE,
    VOICES_URL,
)


@click.group()
def cli():
    """moon — automated feature demo videos with AI voiceover."""


@cli.command()
def init():
    """Set up moon: create venv, install TTS deps, download model."""
    _check_system_deps()
    _setup_venv()
    _download_models()
    _verify_tts()
    click.echo("\n✓ moon init complete!")
    click.echo("  Run `moon skill add` to install the demo-video skill.")


@cli.group()
def skill():
    """Manage moon skills."""


@skill.command("add")
def skill_add():
    """Install the demo-video skill for Claude Code."""
    _install_skill()


@skill.command("update")
def skill_update():
    """Update the demo-video skill to latest version."""
    _install_skill()


def _check_system_deps():
    click.echo("Checking system dependencies...")
    missing = []
    install_hints = {
        "ffmpeg": "brew install ffmpeg (macOS) / pacman -S ffmpeg (Arch) / apt install ffmpeg (Debian)",
        "uv": "brew install uv (macOS) / pacman -S uv (Arch) / curl -LsSf https://astral.sh/uv/install.sh | sh",
        "agent-browser": "npm install -g agent-browser",
    }
    for cmd in ("ffmpeg", "uv", "agent-browser"):
        if not shutil.which(cmd):
            missing.append(cmd)
    if missing:
        click.echo(f"✗ Missing: {', '.join(missing)}")
        for cmd in missing:
            click.echo(f"  → {cmd}: {install_hints[cmd]}")
        sys.exit(1)
    click.echo("  ✓ ffmpeg, uv, agent-browser found")


def _setup_venv():
    click.echo("Setting up Python environment...")
    MOON_HOME.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        ["uv", "venv", str(VENV_DIR), "--python", ">=3.10"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        click.echo(f"  ✗ Failed to create venv: {result.stderr.strip()}")
        sys.exit(1)
    click.echo(f"  ✓ venv created at {VENV_DIR}")

    subprocess.run(
        ["uv", "pip", "install", "--python", str(VENV_PYTHON), *VENV_DEPS],
        check=True,
        capture_output=True,
    )
    click.echo(f"  ✓ installed: {', '.join(VENV_DEPS)}")


def _download_models():
    click.echo("Downloading Kokoro TTS model...")
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    for url, dest in [(MODEL_URL, MODEL_FILE), (VOICES_URL, VOICES_FILE)]:
        if dest.exists():
            click.echo(f"  ✓ {dest.name} already exists, skipping")
            continue
        click.echo(f"  ↓ downloading {dest.name}...")
        subprocess.run(
            ["curl", "-L", "-o", str(dest), url],
            check=True,
        )
        click.echo(f"  ✓ {dest.name} downloaded")


def _verify_tts():
    click.echo("Verifying TTS works...")
    script = (
        "import os; from kokoro_onnx import Kokoro; "
        "m = os.path.expanduser('~/.moon/models/kokoro-v1.0.onnx'); "
        "v = os.path.expanduser('~/.moon/models/voices-v1.0.bin'); "
        "k = Kokoro(m, v); "
        "s, sr = k.create('Test.', voice='af_bella', speed=1.0, lang='en-us'); "
        "print(f'OK: {len(s)} samples at {sr}Hz')"
    )
    result = subprocess.run(
        [str(VENV_PYTHON), "-c", script],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        click.echo(f"  ✗ TTS verification failed: {result.stderr}")
        sys.exit(1)
    click.echo(f"  ✓ {result.stdout.strip()}")


def _install_skill():
    skill_src = _find_skill_source()
    dest = SKILLS_DIR / SKILL_NAME
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(skill_src, dest)
    click.echo(f"✓ Skill installed to {dest}/")
    click.echo("  Ask your agent: \"create a demo video of <url>\"")


def _find_skill_source():
    from pathlib import Path

    candidates = [
        Path(__file__).parent.parent / "skill" / "demo-video",
    ]
    for p in candidates:
        if p.is_dir() and (p / "SKILL.md").exists():
            return p

    click.echo("✗ Could not find skill/demo-video/SKILL.md")
    sys.exit(1)
