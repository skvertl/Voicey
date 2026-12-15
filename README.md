<p align="center">
  <img src="public/voicey-icon.png" alt="Voicey Logo" width="96" />
</p>

<h1 align="center">Voicey</h1>

<p align="center">
  <b>Fast, private, 100% local Text-to-Speech (TTS) desktop app for Windows.</b><br/>
  Select text in any app, press one hotkey, and listen instantly — zero cloud, zero subscriptions.
</p>

<p align="center">
  <img alt="Version" src="https://img.shields.io/badge/version-0.5.0-38bdf8" />
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0284c7" />
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green" />
</p>

<p align="center">
  <img src="docs/screenshots/main.png" alt="Voicey Main" width="760" />
</p>

<details>
<summary><b>More screenshots (Models &amp; Settings)</b></summary>
<br/>
<p align="center">
  <img src="docs/screenshots/models.png" alt="Voicey Models" width="760" />
  <br/><br/>
  <img src="docs/screenshots/settings.png" alt="Voicey Settings" width="760" />
</p>
</details>

---

## Features

- **Global Hotkey Selection Reader** — Highlight text in any browser, editor, or messenger and press your hotkey (default `Menu (0x5D)` or custom) to hear it read aloud immediately.
- **26+ Local TTS Models** — Built-in model manager with search, sorting, quality/speed ratings, and one-click download:
  - **Kokoro-Ru (82M)** & **Kokoro-82M (EN-US / EN-GB)** — natural human-like intonation
  - **Silero (v5 / v4 / v3)** — ultra-fast synthesis (`~30x` faster than real-time)
  - **Qwen3-TTS (0.6B / 1.7B)** — expressive multilingual neural speech
  - **Meta MMS-TTS (14+ languages)** — Russian, English, Ukrainian, German, French, Spanish, Italian, Polish, Turkish, Korean, Hindi, Arabic, Dutch, Portuguese
- **Floating Mini-Overlay & Playback Controls** — Compact always-on-top pill during speech with **Pause / Resume** and **Stop**, plus **Save WAV** export to `Downloads` and **Drag & Drop** for `.txt` / `.md` files.
- **Speaker Preview, Cycle & Per-Model Memory** — Test individual voices, cycle through all speakers, and automatically remember your favorite voice for each model.
- **Smart Text Preprocessing** — Automatic number-to-words (`num2words`), URL stripping, Latin-to-Cyrillic phonetic fallback, and a customizable pronunciation dictionary.
- **Native Rust (Tauri v2) Shell** — Instant window show/hide, system tray, single-instance lock, speed `0.1x–2.0x`, volume slider, output device selector, auto-unload from VRAM/RAM, and GitHub update checker.
- **6 UI Languages & Themes** — English, Русский, Українська, Deutsch, Español, 中文 with System / Light / Dark themes.

## Download & Install (Windows)

1. Download `Voicey_0.5.0_x64-setup.exe` from [GitHub Releases](https://github.com/skvertl/Voicey/releases/latest).
   > **Note on Windows SmartScreen:** Because this is an unsigned open-source build, Windows may show *"Windows protected your PC"*. Click **More info → Run anyway** to proceed.
2. Launch `Voicey.exe`. If Python dependencies are not installed yet, the built-in **First-Run Setup Wizard** will install them automatically in one click.

## Quick Start from Source

```bash
git clone https://github.com/skvertl/Voicey.git
cd Voicey
setup.bat
```

### Run
Double-click `run.bat` or launch the installed `Voicey.exe`.  
Set `VOICEY_MODELS_DIR` if you want to store downloaded models in a custom directory (defaults to `./models`), or `VOICEY_PYTHON` to point to a custom `.venv\Scripts\pythonw.exe`.

## Architecture

- **Desktop Shell:** Rust + Tauri v2 (`src-tauri/`)
- **Frontend:** React + TypeScript + Vite + Tailwind CSS v4 (`src/`)
- **TTS Engine:** Python FastAPI + Uvicorn + PyTorch + `sounddevice` (`backend/app.py`)

## Contributing

Contributions, bug reports, and feature ideas are very welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

## Acknowledgments

- UI layout inspired by [Handy](https://github.com/cjpais/Handy) (MIT License)
- Local TTS engines: [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [Kokoro-Ru](https://huggingface.co/zaakirio/kokoro-ru), [Silero Models](https://github.com/snakers4/silero-models), [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS), and [Meta MMS-TTS](https://huggingface.co/facebook/mms-tts-eng)

## License

MIT — see [LICENSE](LICENSE).
