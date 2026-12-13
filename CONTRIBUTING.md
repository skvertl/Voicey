# Contributing to Voicey

Thank you for your interest in contributing to **Voicey**!

## Development Setup

1. Fork and clone the repository.
2. Create a Python 3.10–3.12 virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Install frontend dependencies:
   ```bash
   npm install --ignore-scripts
   ```
4. Build the frontend after UI changes:
   ```bash
   npx vite build --base=./
   ```
5. Start the app:
   ```bash
   .venv\Scripts\python.exe backend\app.py
   ```

## Adding a New TTS Model or Language

- **New TTS model:** Add an entry to `MODEL_CATALOG` in `backend/app.py`.
- **New UI translation:** Add a dictionary in `src/i18n/voiceyI18n.ts` and register it in `APP_LANGUAGE_OPTIONS`.

## Pull Requests

- Keep changes focused and clean.
- Test that `npx vite build --base=./` and `python -m py_compile backend\app.py backend\ui_window.py` succeed before opening a PR.
