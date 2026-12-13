<p align="center">
  <img src="public/voicey-icon.png" alt="Voicey Logo" width="96" />
</p>

<h1 align="center">Voicey</h1>

<p align="center">
  <b>Fast, private, 100% local Text-to-Speech (TTS) desktop app for Windows.</b><br/>
  Select text in any app, press one hotkey, and listen instantly — zero cloud, zero subscriptions.
</p>

<p align="center">
  <img alt="Version" src="https://img.shields.io/badge/version-0.4.0-38bdf8" />
  <img alt="Platform" src="https://img.shields.io/badge/platform-Windows%2010%2F11-0284c7" />
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green" />
</p>

---

## Features

- **Global Hotkey Selection Reader** — Highlight text in any browser, editor, or messenger and press your hotkey (default `Menu (0x5D)` or custom) to hear it read aloud immediately.
- **26+ Local TTS Models** — Built-in model manager with search, sorting, quality/speed ratings, and one-click download:
  - **Kokoro-Ru (82M)** & **Kokoro-82M (EN-US / EN-GB)** — natural human-like intonation
  - **Silero (v5 / v4 / v3)** — ultra-fast synthesis (`~30x` faster than real-time)
  - **Qwen3-TTS (0.6B / 1.7B)** — expressive multilingual neural speech
  - **Meta MMS-TTS (14+ languages)** — Russian, English, Ukrainian, German, French, Spanish, Italian, Polish, Turkish, Korean, Hindi, Arabic, Dutch, Portuguese
- **Speaker Preview & Cycle** — Test individual voices or cycle through all speakers in one click.
- **Smart Text Preprocessing** — Automatic number-to-words (`num2words`), URL stripping, Latin-to-Cyrillic phonetic fallback, and a customizable pronunciation dictionary.
- **Full Desktop Experience** — Native WebView2 window (`pywebview`), system tray icon with minimize/restore toggle, single-instance lock, playback history, volume & speed sliders, output device selector, and auto-unload from VRAM/RAM.
- **6 UI Languages & Themes** — English, Русский, Українська, Deutsch, Español, 中文 with System / Light / Dark themes.

## Quick Start (Windows)

### Prerequisites
- Windows 10 / 11
- Python 3.10–3.12 (with CUDA PyTorch recommended for GPU acceleration)
- Node.js 18+

### Installation
```bash
git clone https://github.com/skvertl/Voicey.git
cd Voicey
setup.bat
```

Or manually:
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
npm install --ignore-scripts
npx vite build --base=./
```

### Run
Double-click `run.bat` or run:
```bash
.venv\Scripts\pythonw.exe backend\app.py
```

Set `VOICEY_MODELS_DIR` if you want to store downloaded models in a custom directory (defaults to `./models`).

## Architecture

- **Frontend:** React + TypeScript + Vite + Tailwind CSS v4 (`src/`)
- **Backend:** FastAPI + Uvicorn + PyTorch + `sounddevice` + `pystray` (`backend/app.py`)
- **Desktop Window:** Native WebView2 via `pywebview` (`backend/ui_window.py`)

## Contributing

Contributions, bug reports, and feature ideas are very welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) to get started.

## Acknowledgments

- UI structure and design components inspired by [Handy](https://github.com/cjpais/Handy) (MIT License)
- Local TTS engines: [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), [Kokoro-Ru](https://huggingface.co/zaakirio/kokoro-ru), [Silero Models](https://github.com/snakers4/silero-models), [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS), and [Meta MMS-TTS](https://huggingface.co/facebook/mms-tts-eng)

## License

MIT — see [LICENSE](LICENSE).
