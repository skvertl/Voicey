import ctypes
import ctypes.wintypes
import gc
import json
import os
import queue
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import winsound
from datetime import datetime

_mutex_handle = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\VoiceySingleInstanceMutex")
_mutex_exists = ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS

_lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    if _mutex_exists:
        raise OSError("Mutex already exists")
    _lock_socket.bind(("127.0.0.1", 47832))
except OSError:
    try:
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except Exception:
        pass
    try:
        urllib.request.urlopen("http://127.0.0.1:47833/api/show", timeout=1)
    except Exception:
        pass
    raise SystemExit("Voicey is already running.")

VOICEY_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if VOICEY_DIR.startswith("\\\\?\\"):
    VOICEY_DIR = VOICEY_DIR[4:]
_log_file = open(os.path.join(VOICEY_DIR, "voicey.log"), "w", encoding="utf-8", buffering=1)
sys.stdout = _log_file
sys.stderr = _log_file

import numpy as np
import pyperclip
import pystray
import sounddevice as sd
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from num2words import num2words
from PIL import Image, ImageDraw
from pydantic import BaseModel

torch = None
librosa = None


def _ensure_torch():
    global torch
    if torch is None:
        import torch as _t
        _t.set_num_threads(8)
        torch = _t
    return torch


def _ensure_librosa():
    global librosa
    if librosa is None:
        import librosa as _l
        librosa = _l
    return librosa


def _get_qwen_cls():
    try:
        from qwen_tts import Qwen3TTSModel
        return Qwen3TTSModel
    except ImportError:
        return None

SETTINGS_PATH = os.path.join(VOICEY_DIR, "settings.json")
MODELS_ROOT = os.environ.get("VOICEY_MODELS_DIR") or (
    r"D:\Qwen3-TTS\model" if os.path.exists(r"D:\Qwen3-TTS\model") else os.path.join(VOICEY_DIR, "models")
)
QWEN_06B_PATH = os.path.join(MODELS_ROOT, "Qwen3-TTS-12Hz-0.6B-CustomVoice")
QWEN_17B_PATH = os.path.join(MODELS_ROOT, "Qwen3-TTS-12Hz-1.7B-CustomVoice")
SILERO_MODEL_PATH = os.path.join(MODELS_ROOT, "silero", "v5_ru.pt")
SILERO_EN_MODEL_PATH = os.path.join(MODELS_ROOT, "silero", "v3_en.pt")
KOKORO_DIR = os.path.join(MODELS_ROOT, "kokoro-ru")
DIST_DIR = os.path.join(VOICEY_DIR, "dist")
PORT = 47833

VK_APPS = 0x5D
VK_F9 = 0x78

QWEN_SPEAKERS = ["ryan", "serena", "vivian", "aiden", "dylan", "eric", "sohee", "ono_anna", "uncle_fu"]
SILERO_SPEAKERS = ["xenia", "aidar", "baya", "kseniya", "eugene"]
KOKORO_SPEAKERS = ["sveta", "masha", "dima"]

SPEAKER_SAMPLE_NAMES = {
    "sveta": "Света", "masha": "Маша", "dima": "Дима",
    "xenia": "Ксения", "baya": "Бая", "kseniya": "Ксения", "aidar": "Айдар", "eugene": "Евгений",
    "ryan": "Райан", "serena": "Серена", "vivian": "Вивиан", "aiden": "Эйден",
    "dylan": "Дилан", "eric": "Эрик", "sohee": "Сохи", "ono_anna": "Анна", "uncle_fu": "Фу",
}

def _mms_entry(code: str, name: str, lang_label: str, desc: str):
    path = os.path.join(MODELS_ROOT, f"mms-tts-{code}")
    return {
        "id": f"mms_{code}",
        "name": name,
        "description": desc,
        "language": lang_label,
        "size_mb": 145,
        "quality_grade": "B",
        "quality_score": 76,
        "speed_bars": 4,
        "engine": "mms",
        "path": path,
        "check_file": os.path.join(path, "model.safetensors"),
        "hf_repo": f"facebook/mms-tts-{code}",
    }


def _silero_pt_entry(mid: str, name: str, lang_label: str, desc: str, url: str, filename: str, size_mb: int, spk: str):
    path = os.path.join(MODELS_ROOT, "silero_extra", mid)
    return {
        "id": mid,
        "name": name,
        "description": desc,
        "language": lang_label,
        "size_mb": size_mb,
        "quality_grade": "B+",
        "quality_score": 82,
        "speed_bars": 4,
        "engine": "silero_pt",
        "url": url,
        "default_speaker": spk,
        "path": path,
        "check_file": os.path.join(path, filename),
    }


MODEL_CATALOG = [
    {
        "id": "kokoro",
        "name": "Kokoro-Ru (82M)",
        "description": "Живые человеческие интонации StyleTTS2 + высокая скорость + автоударения",
        "language": "RU + EN",
        "size_mb": 350,
        "quality_grade": "A",
        "quality_score": 92,
        "speed_bars": 4,
        "engine": "kokoro_ru",
        "path": KOKORO_DIR,
        "check_file": os.path.join(KOKORO_DIR, "kokoro-ru-v2-base.pth"),
    },
    {
        "id": "silero",
        "name": "Silero v5 (RU + EN)",
        "description": "Сверхбыстрая локальная озвучка (31x быстрее реального времени), 48 кГц",
        "language": "RU + EN",
        "size_mb": 240,
        "quality_grade": "B+",
        "quality_score": 85,
        "speed_bars": 4,
        "engine": "silero_ru_en",
        "path": os.path.join(MODELS_ROOT, "silero"),
        "check_file": SILERO_MODEL_PATH,
    },
    {
        "id": "qwen_06b",
        "name": "Qwen3-TTS 0.6B CustomVoice",
        "description": "Мультиязычная нейросеть (RU/EN без акцента), повышенная выразительность",
        "language": "Multi",
        "size_mb": 1650,
        "quality_grade": "A+",
        "quality_score": 96,
        "speed_bars": 2,
        "engine": "qwen",
        "path": QWEN_06B_PATH,
        "check_file": os.path.join(QWEN_06B_PATH, "model.safetensors"),
        "hf_repo": "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice",
    },
    {
        "id": "qwen_17b",
        "name": "Qwen3-TTS 1.7B CustomVoice",
        "description": "Флагманское студийное качество и эмоции (требует больше VRAM)",
        "language": "Multi",
        "size_mb": 3550,
        "quality_grade": "A+",
        "quality_score": 99,
        "speed_bars": 1,
        "engine": "qwen",
        "path": QWEN_17B_PATH,
        "check_file": os.path.join(QWEN_17B_PATH, "model.safetensors"),
        "hf_repo": "Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",
    },
    {
        "id": "kokoro_en_us",
        "name": "Kokoro-82M (English US)",
        "description": "Естественный американский английский (af_heart), StyleTTS2 82M",
        "language": "EN-US",
        "size_mb": 325,
        "quality_grade": "A",
        "quality_score": 93,
        "speed_bars": 4,
        "engine": "kokoro_hf",
        "lang_code": "a",
        "default_speaker": "af_heart",
        "path": os.path.join(MODELS_ROOT, "kokoro-82m"),
        "check_file": os.path.join(MODELS_ROOT, "kokoro-82m", "kokoro-v1_0.pth"),
        "hf_repo": "hexgrad/Kokoro-82M",
    },
    {
        "id": "kokoro_en_gb",
        "name": "Kokoro-82M (English UK)",
        "description": "Британский английский (bf_emma), StyleTTS2 82M",
        "language": "EN-GB",
        "size_mb": 325,
        "quality_grade": "A",
        "quality_score": 92,
        "speed_bars": 4,
        "engine": "kokoro_hf",
        "lang_code": "b",
        "default_speaker": "bf_emma",
        "path": os.path.join(MODELS_ROOT, "kokoro-82m"),
        "check_file": os.path.join(MODELS_ROOT, "kokoro-82m", "kokoro-v1_0.pth"),
        "hf_repo": "hexgrad/Kokoro-82M",
    },
    _silero_pt_entry("silero_ru_v4", "Silero v4 (RU)", "RU", "Классическая русская модель Silero v4 (48 кГц)", "https://models.silero.ai/models/tts/ru/v4_ru.pt", "v4_ru.pt", 102, "xenia"),
    _silero_pt_entry("silero_ru_v3", "Silero v3.1 (RU)", "RU", "Компактная русская модель Silero v3.1", "https://models.silero.ai/models/tts/ru/v3_1_ru.pt", "v3_1_ru.pt", 98, "xenia"),
    _silero_pt_entry("silero_ua_v4", "Silero v4 (UA)", "UK", "Украинская модель Silero v4 (mykyta)", "https://models.silero.ai/models/tts/ua/v4_ua.pt", "v4_ua.pt", 72, "mykyta"),
    _silero_pt_entry("silero_de_v3", "Silero v3 (DE)", "DE", "Немецкая модель Silero v3 (thorsten)", "https://models.silero.ai/models/tts/de/v3_de.pt", "v3_de.pt", 88, "thorsten"),
    _silero_pt_entry("silero_es_v3", "Silero v3 (ES)", "ES", "Испанская модель Silero v3 (es_0)", "https://models.silero.ai/models/tts/es/v3_es.pt", "v3_es.pt", 82, "es_0"),
    _silero_pt_entry("silero_fr_v3", "Silero v3 (FR)", "FR", "Французская модель Silero v3 (fr_0)", "https://models.silero.ai/models/tts/fr/v3_fr.pt", "v3_fr.pt", 82, "fr_0"),
    _mms_entry("rus", "MMS-TTS Russian", "RU", "Нейросеть VITS от Meta для русского языка"),
    _mms_entry("eng", "MMS-TTS English", "EN", "Нейросеть VITS от Meta для английского языка"),
    _mms_entry("ukr", "MMS-TTS Ukrainian", "UK", "Нейросеть VITS от Meta для украинского языка"),
    _mms_entry("deu", "MMS-TTS German", "DE", "Нейросеть VITS от Meta для немецкого языка"),
    _mms_entry("fra", "MMS-TTS French", "FR", "Нейросеть VITS от Meta для французского языка"),
    _mms_entry("spa", "MMS-TTS Spanish", "ES", "Нейросеть VITS от Meta для испанского языка"),
    _mms_entry("ita", "MMS-TTS Italian", "IT", "Нейросеть VITS от Meta для итальянского языка"),
    _mms_entry("por", "MMS-TTS Portuguese", "PT", "Нейросеть VITS от Meta для португальского языка"),
    _mms_entry("pol", "MMS-TTS Polish", "PL", "Нейросеть VITS от Meta для польского языка"),
    _mms_entry("tur", "MMS-TTS Turkish", "TR", "Нейросеть VITS от Meta для турецкого языка"),
    _mms_entry("kor", "MMS-TTS Korean", "KO", "Нейросеть VITS от Meta для корейского языка"),
    _mms_entry("hin", "MMS-TTS Hindi", "HI", "Нейросеть VITS от Meta для хинди"),
    _mms_entry("ara", "MMS-TTS Arabic", "AR", "Нейросеть VITS от Meta для арабского языка"),
    _mms_entry("nld", "MMS-TTS Dutch", "NL", "Нейросеть VITS от Meta для нидерландского языка"),
]

MODEL_BY_ID = {m["id"]: m for m in MODEL_CATALOG}

_LATIN_DIGRAPHS = [
    ("tion", "шн"), ("sion", "жн"), ("ch", "ч"), ("sh", "ш"), ("th", "з"),
    ("ph", "ф"), ("oo", "у"), ("ee", "и"), ("ea", "и"), ("ou", "ау"),
    ("ck", "к"), ("qu", "кв"), ("ng", "нг"),
]
_LATIN_MAP = {
    "a": "а", "b": "б", "c": "к", "d": "д", "e": "е", "f": "ф", "g": "г",
    "h": "х", "i": "и", "j": "дж", "k": "к", "l": "л", "m": "м", "n": "н",
    "o": "о", "p": "п", "q": "к", "r": "р", "s": "с", "t": "т", "u": "у",
    "v": "в", "w": "в", "x": "кс", "y": "й", "z": "з",
}
DEFAULT_CUSTOM_WORDS = {
    "github": "гитхаб",
    "tiktok": "тикток",
    "ticktick": "тиктик",
    "chrome": "хром",
    "windows": "виндоус",
    "voicey": "войси",
    "antigravity": "антигравити",
    "python": "пайтон",
    "fastapi": "фастапи",
    "gpu": "джи пи ю",
    "cpu": "си пи ю",
    "vram": "вирам",
    "tts": "ти ти эс",
}


def get_startup_shortcut_path() -> str:
    appdata = os.environ.get("APPDATA", "")
    return os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup", "Voicey.lnk")


def clean_text_for_tts(text: str, strip_urls: bool = True) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    if strip_urls:
        text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_`#>~|]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_into_chunks(text: str, strip_urls: bool = True, max_chars: int = 120) -> list[str]:
    text = clean_text_for_tts(text, strip_urls=strip_urls)
    if not text:
        return []
    parts = re.split(r"(?<=[.!?…;:\n])\s+", text)
    chunks, buf = [], ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(buf) + len(part) + 1 <= max_chars:
            buf = f"{buf} {part}".strip() if buf else part
        else:
            if buf:
                chunks.append(buf)
            if len(part) <= max_chars:
                buf = part
            else:
                words = part.split(" ")
                sub = ""
                for w in words:
                    if len(sub) + len(w) + 1 <= max_chars:
                        sub = f"{sub} {w}".strip() if sub else w
                    else:
                        if sub:
                            chunks.append(sub)
                        sub = w
                buf = sub
    if buf:
        chunks.append(buf)
    return chunks


class VoiceyBackend:
    def __init__(self):
        self.active_model = "kokoro"
        self.speaker = "sveta"
        self.speed = 1.0
        self.volume = 1.0
        self.output_device = "default"
        self.language_mode = "auto"  # auto | russian | english
        self.hotkey_vk = VK_APPS
        self.hotkey_ctrl = False
        self.hotkey_alt = False
        self.hotkey_shift = False
        self.hotkey_label = "Menu (0x5D)"
        self.theme = "dark"
        self.app_language = "ru"
        self.start_hidden = False
        self.unload_timeout = 300  # 0 = never
        self.audio_feedback = False
        self.read_numbers = True
        self.strip_urls = True
        self.history_limit = 20
        self.custom_words = dict(DEFAULT_CUSTOM_WORDS)
        self.speaker_by_model = {}
        self._load_settings()

        self.qwen_models = {}
        self.silero_model = None
        self.silero_en_model = None
        self.kokoro_g2p = None
        self.kokoro_models = {}
        self.kokoro_packs = {}
        self.extra_models = {}  # id -> loaded model/pipeline tuple
        self.model_lock = threading.Lock()
        self.last_used = 0.0
        self.is_speaking = False
        self.is_paused = False
        self.is_loading = False
        self.stop_event = threading.Event()
        self.icon = None
        self.history = []
        self._last_hotkey_ts = 0.0
        self._exiting = False
        self.recording_hotkey = False
        self.download_state = {}  # model_id -> {"downloading": bool, "progress": int, "error": str}
        self._ui_lock = threading.Lock()
        self._last_ui_launch = 0.0
        self._ui_proc = None

    def _load_settings(self):
        if os.path.exists(SETTINGS_PATH):
            try:
                with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if d.get("model") in MODEL_BY_ID:
                    self.active_model = d["model"]
                elif d.get("model") == "qwen":
                    self.active_model = "qwen_06b"
                if isinstance(d.get("speaker"), str):
                    self.speaker = d["speaker"]
                if isinstance(d.get("speed"), (int, float)):
                    self.speed = max(0.1, min(2.0, float(d["speed"])))
                if isinstance(d.get("volume"), (int, float)):
                    self.volume = max(0.0, min(1.0, float(d["volume"])))
                if isinstance(d.get("output_device"), str):
                    self.output_device = d["output_device"]
                if d.get("language_mode") in ("auto", "russian", "english"):
                    self.language_mode = d["language_mode"]
                if isinstance(d.get("hotkey_vk"), int):
                    self.hotkey_vk = d["hotkey_vk"]
                    self.hotkey_ctrl = bool(d.get("hotkey_ctrl", False))
                    self.hotkey_alt = bool(d.get("hotkey_alt", False))
                    self.hotkey_shift = bool(d.get("hotkey_shift", False))
                    self.hotkey_label = str(d.get("hotkey_label", "Menu (0x5D)"))
                if d.get("theme") in ("system", "dark", "light"):
                    self.theme = d["theme"]
                if d.get("app_language") in ("ru", "en", "de", "es", "uk", "zh"):
                    self.app_language = d["app_language"]
                self.start_hidden = bool(d.get("start_hidden", False))
                if isinstance(d.get("unload_timeout"), int):
                    self.unload_timeout = d["unload_timeout"]
                self.audio_feedback = bool(d.get("audio_feedback", False))
                self.read_numbers = bool(d.get("read_numbers", True))
                self.strip_urls = bool(d.get("strip_urls", True))
                if isinstance(d.get("history_limit"), int):
                    self.history_limit = max(5, min(100, d["history_limit"]))
                if isinstance(d.get("custom_words"), dict):
                    self.custom_words = d["custom_words"]
                if isinstance(d.get("speaker_by_model"), dict):
                    self.speaker_by_model = d["speaker_by_model"]
            except Exception as e:
                print(f"Failed to load settings: {e}", flush=True)

    def _save_settings(self):
        try:
            with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
                json.dump({
                    "model": self.active_model,
                    "speaker": self.speaker,
                    "speed": self.speed,
                    "volume": self.volume,
                    "output_device": self.output_device,
                    "language_mode": self.language_mode,
                    "hotkey_vk": self.hotkey_vk,
                    "hotkey_ctrl": self.hotkey_ctrl,
                    "hotkey_alt": self.hotkey_alt,
                    "hotkey_shift": self.hotkey_shift,
                    "hotkey_label": self.hotkey_label,
                    "theme": self.theme,
                    "app_language": self.app_language,
                    "start_hidden": self.start_hidden,
                    "unload_timeout": self.unload_timeout,
                    "audio_feedback": self.audio_feedback,
                    "read_numbers": self.read_numbers,
                    "strip_urls": self.strip_urls,
                    "history_limit": self.history_limit,
                    "custom_words": self.custom_words,
                    "speaker_by_model": self.speaker_by_model,
                }, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Failed to save settings: {e}", flush=True)

    def _is_loaded(self) -> bool:
        if self.active_model == "kokoro":
            return len(self.kokoro_models) > 0
        if self.active_model == "silero":
            return self.silero_model is not None
        if self.active_model in self.qwen_models:
            return True
        return self.active_model in self.extra_models

    def get_output_devices(self):
        devices = [{"name": "default", "label": "По умолчанию (Windows)"}]
        seen = set()
        try:
            hostapi = sd.default.hostapi
            for dev in sd.query_devices():
                if dev.get("max_output_channels", 0) > 0 and dev.get("hostapi") == hostapi:
                    name = dev["name"]
                    if name not in seen:
                        seen.add(name)
                        devices.append({"name": name, "label": name})
        except Exception:
            pass
        return devices

    def _resolve_device_index(self):
        if not self.output_device or self.output_device == "default":
            return None
        try:
            hostapi = sd.default.hostapi
            for idx, dev in enumerate(sd.query_devices()):
                if dev.get("max_output_channels", 0) > 0 and dev.get("hostapi") == hostapi:
                    if dev["name"] == self.output_device:
                        return idx
        except Exception:
            pass
        return None

    def get_models(self):
        result = []
        for m in MODEL_CATALOG:
            installed = os.path.exists(m["check_file"])
            dl = self.download_state.get(m["id"], {"downloading": False, "progress": 0, "error": ""})
            result.append({
                "id": m["id"],
                "name": m["name"],
                "description": m["description"],
                "language": m.get("language", "Multi"),
                "size_mb": m["size_mb"],
                "quality_grade": m.get("quality_grade", "B"),
                "quality_score": m.get("quality_score", 80),
                "speed_bars": m.get("speed_bars", 3),
                "installed": installed,
                "active": self.active_model == m["id"],
                "downloading": dl["downloading"],
                "progress": dl["progress"],
                "error": dl.get("error", ""),
            })
        return result

    def download_model(self, model_id: str):
        entry = next((m for m in MODEL_CATALOG if m["id"] == model_id), None)
        if not entry or self.download_state.get(model_id, {}).get("downloading"):
            return
        self.download_state[model_id] = {"downloading": True, "progress": 2, "error": ""}

        def worker():
            try:
                if model_id == "silero":
                    os.makedirs(entry["path"], exist_ok=True)
                    urllib.request.urlretrieve("https://models.silero.ai/models/tts/ru/v5_ru.pt", SILERO_MODEL_PATH)
                    self.download_state[model_id]["progress"] = 60
                    urllib.request.urlretrieve("https://models.silero.ai/models/tts/en/v3_en.pt", SILERO_EN_MODEL_PATH)
                elif model_id == "kokoro":
                    from huggingface_hub import snapshot_download
                    os.environ["HF_HUB_DISABLE_XET"] = "1"
                    snapshot_download(
                        "zaakirio/kokoro-ru",
                        local_dir=KOKORO_DIR,
                        ignore_patterns=["onnx/*", "samples/*", "*.png"],
                    )
                elif entry.get("engine") == "silero_pt":
                    os.makedirs(entry["path"], exist_ok=True)
                    urllib.request.urlretrieve(entry["url"], entry["check_file"])
                elif entry.get("engine") in ("kokoro_hf", "mms"):
                    from huggingface_hub import snapshot_download
                    os.environ["HF_HUB_DISABLE_XET"] = "1"
                    os.makedirs(entry["path"], exist_ok=True)
                    self.download_state[model_id]["progress"] = 15
                    snapshot_download(
                        entry["hf_repo"],
                        local_dir=entry["path"],
                        ignore_patterns=["*.md", "*.png", "*.txt", "samples/*"] if entry.get("engine") == "kokoro_hf" else ["*.md"],
                    )
                elif "hf_repo" in entry:
                    aria2 = r"C:\Users\user\AppData\Local\Microsoft\WinGet\Packages\aria2.aria2_Microsoft.Winget.Source_8wekyb3d8bbwe\aria2-1.37.0-win-64bit-build1\aria2c.exe"
                    base_dir = entry["path"]
                    os.makedirs(os.path.join(base_dir, "speech_tokenizer"), exist_ok=True)
                    files = [
                        "config.json", "generation_config.json", "merges.txt",
                        "model.safetensors", "preprocessor_config.json", "tokenizer_config.json", "vocab.json",
                        "speech_tokenizer/config.json", "speech_tokenizer/configuration.json",
                        "speech_tokenizer/model.safetensors", "speech_tokenizer/preprocessor_config.json",
                    ]
                    for i, f in enumerate(files):
                        url = f"https://huggingface.co/{entry['hf_repo']}/resolve/main/{f}"
                        out_file = os.path.join(base_dir, f.replace("/", "\\"))
                        out_dir = os.path.dirname(out_file)
                        out_name = os.path.basename(out_file)
                        if os.path.exists(aria2):
                            subprocess.run(
                                [aria2, "-x", "16", "-s", "16", "-k", "1M", "-c", "--allow-overwrite=true",
                                 f"--dir={out_dir}", f"--out={out_name}", url],
                                check=True,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                        else:
                            urllib.request.urlretrieve(url, out_file)
                        self.download_state[model_id]["progress"] = int(((i + 1) / len(files)) * 100)
                self.download_state[model_id] = {"downloading": False, "progress": 100, "error": ""}
                print(f"Downloaded model {model_id} successfully!", flush=True)
            except Exception as e:
                self.download_state[model_id] = {"downloading": False, "progress": 0, "error": str(e)}
                print(f"Download error for {model_id}: {e}", flush=True)

        threading.Thread(target=worker, daemon=True).start()

    def delete_model(self, model_id: str):
        if model_id == self.active_model:
            return
        entry = next((m for m in MODEL_CATALOG if m["id"] == model_id), None)
        if not entry:
            return
        with self.model_lock:
            if model_id == "kokoro":
                self.kokoro_models.clear()
                self.kokoro_packs.clear()
                self.kokoro_g2p = None
            elif model_id == "silero":
                self.silero_model = None
            elif model_id in self.qwen_models:
                del self.qwen_models[model_id]
            elif model_id in self.extra_models:
                del self.extra_models[model_id]
            gc.collect()
            if torch is not None and torch.cuda.is_available():
                torch.cuda.empty_cache()
        if os.path.exists(entry["path"]):
            shutil.rmtree(entry["path"], ignore_errors=True)

    def get_status(self):
        loaded = self._is_loaded()
        names = {m["id"]: m["name"] for m in MODEL_CATALOG}
        model_name = names.get(self.active_model, "Kokoro-Ru")
        if self.is_speaking:
            label = f"Озвучиваю ({model_name} • {self.speaker})..."
        elif self.is_loading:
            label = f"Загрузка {model_name}..."
        elif loaded:
            label = f"Готов • {model_name} ({self.speaker})"
        else:
            label = f"Спит • {model_name}"
        return {
            "speaking": self.is_speaking,
            "paused": self.is_paused,
            "loaded": loaded,
            "loading": self.is_loading,
            "model": self.active_model,
            "speaker": self.speaker,
            "speed": self.speed,
            "volume": self.volume,
            "output_device": self.output_device,
            "language_mode": self.language_mode,
            "hotkey_label": self.hotkey_label,
            "autostart": os.path.exists(get_startup_shortcut_path()),
            "start_hidden": self.start_hidden,
            "unload_timeout": self.unload_timeout,
            "audio_feedback": self.audio_feedback,
            "read_numbers": self.read_numbers,
            "strip_urls": self.strip_urls,
            "history_limit": self.history_limit,
            "custom_words": self.custom_words,
            "theme": self.theme,
            "app_language": self.app_language,
            "label": label,
        }

    def update_settings(self, patch: dict):
        if "model" in patch and patch["model"] in MODEL_BY_ID:
            m = patch["model"]
            if self.is_speaking:
                self.stop_speaking()
            self.active_model = m
            saved_spk = self.speaker_by_model.get(m)
            if m == "kokoro":
                self.speaker = saved_spk if saved_spk in KOKORO_SPEAKERS else "sveta"
            elif m == "silero":
                self.speaker = saved_spk if saved_spk in SILERO_SPEAKERS else "xenia"
            elif m.startswith("qwen"):
                self.speaker = saved_spk if saved_spk in QWEN_SPEAKERS else "ryan"
            elif saved_spk:
                self.speaker = saved_spk
            threading.Thread(target=self.ensure_model, daemon=True).start()
        if "speaker" in patch and isinstance(patch["speaker"], str):
            self.speaker = patch["speaker"]
            self.speaker_by_model[self.active_model] = self.speaker
            if self.speaker in KOKORO_SPEAKERS and self.active_model == "kokoro":
                threading.Thread(target=self.ensure_model, daemon=True).start()
        if "speed" in patch:
            self.speed = max(0.1, min(2.0, float(patch["speed"])))
        if "volume" in patch:
            self.volume = max(0.0, min(1.0, float(patch["volume"])))
        if "output_device" in patch and isinstance(patch["output_device"], str):
            self.output_device = patch["output_device"]
        if "language_mode" in patch and patch["language_mode"] in ("auto", "russian", "english"):
            self.language_mode = patch["language_mode"]
        if "theme" in patch and patch["theme"] in ("system", "dark", "light"):
            self.theme = patch["theme"]
        if "app_language" in patch and patch["app_language"] in ("ru", "en", "de", "es", "uk", "zh"):
            self.app_language = patch["app_language"]
        if "start_hidden" in patch:
            self.start_hidden = bool(patch["start_hidden"])
        if "unload_timeout" in patch:
            self.unload_timeout = int(patch["unload_timeout"])
        if "audio_feedback" in patch:
            self.audio_feedback = bool(patch["audio_feedback"])
        if "read_numbers" in patch:
            self.read_numbers = bool(patch["read_numbers"])
        if "strip_urls" in patch:
            self.strip_urls = bool(patch["strip_urls"])
        if "history_limit" in patch:
            self.history_limit = max(5, min(100, int(patch["history_limit"])))
            self.history = self.history[:self.history_limit]
        if "custom_words" in patch and isinstance(patch["custom_words"], dict):
            self.custom_words = patch["custom_words"]
        if "autostart" in patch:
            self.set_autostart(bool(patch["autostart"]))
        self._save_settings()

    def set_hotkey(self, vk: int, ctrl: bool, alt: bool, shift: bool, label: str):
        self.hotkey_vk = int(vk)
        self.hotkey_ctrl = bool(ctrl)
        self.hotkey_alt = bool(alt)
        self.hotkey_shift = bool(shift)
        self.hotkey_label = label
        self._save_settings()
        print(f"Hotkey updated to {label} (vk={vk})", flush=True)

    def _get_pythonw(self) -> str:
        venv_pyw = os.path.join(sys.prefix, "Scripts", "pythonw.exe")
        if os.path.exists(venv_pyw):
            return venv_pyw
        exe_pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
        if os.path.exists(exe_pyw):
            return exe_pyw
        return sys.executable

    def set_autostart(self, enabled: bool):
        lnk = get_startup_shortcut_path()
        if enabled:
            pyw = self._get_pythonw()
            app_py = os.path.join(VOICEY_DIR, "backend", "app.py")
            ps = (
                f'$w = New-Object -ComObject WScript.Shell; '
                f'$s = $w.CreateShortcut("{lnk}"); '
                f'$s.TargetPath = "{pyw}"; '
                f'$s.Arguments = "`"{app_py}`""; '
                f'$s.WorkingDirectory = "{VOICEY_DIR}"; '
                f'$s.Save()'
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
        else:
            if os.path.exists(lnk):
                os.remove(lnk)

    def _normalize_text(self, text: str, lang: str) -> str:
        text = re.sub(r"[•/\\|()\[\]{}]+", ", ", text)
        if self.read_numbers:
            def _num(m):
                try:
                    val = int(m.group(0))
                    if val <= 10**12:
                        return num2words(val, lang="ru" if lang == "russian" else "en")
                except Exception:
                    pass
                return m.group(0)
            text = re.sub(r"\d+", _num, text)
        if lang == "russian":
            def _conv(m):
                raw = m.group(0)
                low = raw.lower()
                if low in self.custom_words:
                    return self.custom_words[low]
                for src, dst in _LATIN_DIGRAPHS:
                    low = low.replace(src, dst)
                return "".join(_LATIN_MAP.get(ch, ch) for ch in low)
            text = re.sub(r"[A-Za-z]+", _conv, text)
            # Also apply custom words for Cyrillic words if present
            for k, v in self.custom_words.items():
                if re.search(r"[а-яА-ЯёЁ]", k):
                    text = re.sub(rf"\b{re.escape(k)}\b", v, text, flags=re.IGNORECASE)
        text = re.sub(r"\s+", " ", text).strip()
        if text and text[-1] not in ".!?…":
            text += "."
        return text

    def _detect_lang(self, chunk: str) -> str:
        if self.language_mode in ("russian", "english"):
            return self.language_mode
        return "russian" if re.search(r"[а-яА-ЯёЁ]", chunk) else "english"

    def ensure_model(self):
        with self.model_lock:
            _ensure_torch()
            if self.active_model == "kokoro":
                ckpt_key = "dima" if self.speaker == "dima" else "base"
                if self.kokoro_g2p is None or ckpt_key not in self.kokoro_models or self.speaker not in self.kokoro_packs:
                    self.is_loading = True
                    try:
                        if KOKORO_DIR not in sys.path:
                            sys.path.insert(0, KOKORO_DIR)
                        from kokoro import KModel
                        from ru_g2p import RuG2P
                        if self.kokoro_g2p is None:
                            self.kokoro_g2p = RuG2P()
                        if ckpt_key not in self.kokoro_models:
                            pth = "kokoro-ru-v2-dima.pth" if ckpt_key == "dima" else "kokoro-ru-v2-base.pth"
                            self.kokoro_models[ckpt_key] = KModel(
                                repo_id="zaakirio/kokoro-ru",
                                config=os.path.join(KOKORO_DIR, "config.json"),
                                model=os.path.join(KOKORO_DIR, pth),
                            ).to("cuda").eval()
                        spk = self.speaker if self.speaker in KOKORO_SPEAKERS else "sveta"
                        if spk not in self.kokoro_packs:
                            self.kokoro_packs[spk] = torch.load(
                                os.path.join(KOKORO_DIR, "voices", f"{spk}.pt"),
                                map_location="cuda",
                                weights_only=False,
                            )
                        if self.silero_en_model is None and os.path.exists(SILERO_EN_MODEL_PATH):
                            imp_en = torch.package.PackageImporter(SILERO_EN_MODEL_PATH)
                            m_en = imp_en.load_pickle("tts_models", "model")
                            m_en.to(torch.device("cpu"))
                            self.silero_en_model = m_en
                        print(f"Kokoro-Ru ({spk}) loaded!", flush=True)
                    finally:
                        self.is_loading = False
            elif self.active_model == "silero":
                if self.silero_model is None:
                    self.is_loading = True
                    try:
                        imp = torch.package.PackageImporter(SILERO_MODEL_PATH)
                        m = imp.load_pickle("tts_models", "model")
                        m.to(torch.device("cpu"))
                        self.silero_model = m
                        if self.silero_en_model is None and os.path.exists(SILERO_EN_MODEL_PATH):
                            imp_en = torch.package.PackageImporter(SILERO_EN_MODEL_PATH)
                            m_en = imp_en.load_pickle("tts_models", "model")
                            m_en.to(torch.device("cpu"))
                            self.silero_en_model = m_en
                        print("Silero RU+EN loaded!", flush=True)
                    finally:
                        self.is_loading = False
            elif self.active_model in ("qwen_06b", "qwen_17b"):
                path = QWEN_17B_PATH if self.active_model == "qwen_17b" else QWEN_06B_PATH
                qwen_cls = _get_qwen_cls()
                if qwen_cls is not None and self.active_model not in self.qwen_models and os.path.exists(path):
                    self.is_loading = True
                    try:
                        self.qwen_models[self.active_model] = qwen_cls.from_pretrained(
                            path,
                            device_map="cuda:0",
                            dtype=torch.bfloat16,
                            attn_implementation="sdpa",
                        )
                        print(f"{self.active_model} loaded in GPU!", flush=True)
                    finally:
                        self.is_loading = False
            else:
                entry = MODEL_BY_ID.get(self.active_model)
                if entry and self.active_model not in self.extra_models and os.path.exists(entry["check_file"]):
                    self.is_loading = True
                    try:
                        eng = entry.get("engine")
                        if eng == "silero_pt":
                            imp = torch.package.PackageImporter(entry["check_file"])
                            m = imp.load_pickle("tts_models", "model")
                            m.to(torch.device("cpu"))
                            self.extra_models[self.active_model] = ("silero_pt", m, entry.get("default_speaker", "xenia"))
                        elif eng == "kokoro_hf":
                            from kokoro import KPipeline
                            pipe = KPipeline(lang_code=entry.get("lang_code", "a"))
                            self.extra_models[self.active_model] = ("kokoro_hf", pipe, entry.get("default_speaker", "af_heart"))
                        elif eng == "mms":
                            from transformers import VitsModel, AutoTokenizer
                            tok = AutoTokenizer.from_pretrained(entry["path"])
                            mdl = VitsModel.from_pretrained(entry["path"]).to("cuda" if torch.cuda.is_available() else "cpu").eval()
                            self.extra_models[self.active_model] = ("mms", mdl, tok)
                        print(f"Loaded {self.active_model}!", flush=True)
                    except Exception as e:
                        print(f"Failed loading {self.active_model}: {e}", flush=True)
                    finally:
                        self.is_loading = False
            self.last_used = time.time()

    def unload_model(self):
        with self.model_lock:
            self.kokoro_models.clear()
            self.kokoro_packs.clear()
            self.kokoro_g2p = None
            self.qwen_models.clear()
            self.silero_model = None
            self.silero_en_model = None
            self.extra_models.clear()
            gc.collect()
            if torch is not None and torch.cuda.is_available():
                torch.cuda.empty_cache()
            print("Models unloaded.", flush=True)

    def _idle_watcher(self):
        while not self._exiting:
            time.sleep(20)
            if self.unload_timeout > 0 and not self.is_speaking and self._is_loaded():
                if time.time() - self.last_used > self.unload_timeout:
                    self.unload_model()

    def stop_speaking(self):
        self.is_paused = False
        self.stop_event.set()
        try:
            sd.stop()
        except Exception:
            pass

    def toggle_pause(self):
        if self.is_speaking:
            self.is_paused = not self.is_paused
            if self.is_paused:
                try:
                    sd.stop()
                except Exception:
                    pass

    def _post_audio(self, audio: np.ndarray, sr: int, apply_stretch: bool) -> tuple[np.ndarray, int]:
        if apply_stretch and abs(self.speed - 1.0) > 0.03:
            try:
                audio = _ensure_librosa().effects.time_stretch(audio, rate=float(self.speed))
            except Exception:
                pass
        if abs(self.volume - 1.0) > 0.01:
            audio = audio * float(self.volume)
        return np.clip(audio, -1.0, 1.0).astype(np.float32), sr

    def _synthesize_chunk(self, chunk: str, model_id: str, spk: str) -> tuple[np.ndarray, int] | None:
        lang = self._detect_lang(chunk)
        if model_id == "kokoro":
            if lang == "english" and self.silero_en_model is not None:
                en_text = self._normalize_text(chunk, "english")
                if not re.search(r"[A-Za-z]", en_text):
                    return None
                en_spk = "en_21" if spk == "dima" else "en_0"
                wav = self.silero_en_model.apply_tts(text=en_text, speaker=en_spk, sample_rate=48000)
                pad = np.zeros(int(48000 * 0.10), dtype=np.float32)
                arr = np.concatenate([wav.detach().cpu().numpy().astype(np.float32), pad])
                return self._post_audio(arr, 48000, apply_stretch=True)

            ru_text = self._normalize_text(chunk, "russian")
            if not re.search(r"[а-яА-ЯёЁ]", ru_text):
                return None
            ckpt_key = "dima" if spk == "dima" else "base"
            k_model = self.kokoro_models.get(ckpt_key)
            k_pack = self.kokoro_packs.get(spk)
            if k_model is None or k_pack is None:
                return None
            ipa, _ = self.kokoro_g2p(ru_text)
            if not ipa:
                return None
            ref_idx = min(max(len(ipa) - 1, 0), len(k_pack) - 1)
            with torch.no_grad():
                wav = k_model(ipa, k_pack[ref_idx], float(self.speed), return_output=True).audio
            pad = np.zeros(int(24000 * 0.10), dtype=np.float32)
            arr = np.concatenate([wav.detach().cpu().numpy().astype(np.float32), pad])
            return self._post_audio(arr, 24000, apply_stretch=False)

        if model_id == "silero":
            if lang == "english" and self.silero_en_model is not None:
                en_text = self._normalize_text(chunk, "english")
                if not re.search(r"[A-Za-z]", en_text):
                    return None
                en_spk = "en_21" if spk in ("aidar", "eugene") else "en_0"
                wav = self.silero_en_model.apply_tts(text=en_text, speaker=en_spk, sample_rate=48000)
            else:
                ru_text = self._normalize_text(chunk, "russian")
                if not re.search(r"[а-яА-ЯёЁ]", ru_text):
                    return None
                wav = self.silero_model.apply_tts(text=ru_text, speaker=spk, sample_rate=48000)
            pad = np.zeros(int(48000 * 0.12), dtype=np.float32)
            arr = np.concatenate([wav.detach().cpu().numpy().astype(np.float32), pad])
            return self._post_audio(arr, 48000, apply_stretch=True)

        if model_id in self.qwen_models:
            qm = self.qwen_models.get(model_id)
            if qm is None:
                return None
            wavs, sr = qm.generate_custom_voice(text=chunk, language=lang, speaker=spk)
            return self._post_audio(np.asarray(wavs[0], dtype=np.float32), sr, apply_stretch=True)

        extra = self.extra_models.get(model_id)
        if not extra:
            return None
        eng = extra[0]
        if eng == "silero_pt":
            _, mdl, def_spk = extra
            txt = self._normalize_text(chunk, "russian" if "ru" in model_id else "english")
            wav = mdl.apply_tts(text=txt, speaker=def_spk, sample_rate=48000)
            arr = wav.detach().cpu().numpy().astype(np.float32)
            return self._post_audio(arr, 48000, apply_stretch=True)
        if eng == "kokoro_hf":
            _, pipe, def_spk = extra
            chunks_audio = [audio for _, _, audio in pipe(chunk, voice=def_spk, speed=float(self.speed))]
            if not chunks_audio:
                return None
            arr = np.concatenate([np.asarray(a, dtype=np.float32) for a in chunks_audio])
            return self._post_audio(arr, 24000, apply_stretch=False)
        if eng == "mms":
            _, mdl, tok = extra
            dev = next(mdl.parameters()).device
            inputs = tok(chunk, return_tensors="pt").to(dev)
            with torch.no_grad():
                out = mdl(**inputs).waveform
            arr = out.squeeze().detach().cpu().numpy().astype(np.float32)
            sr = int(getattr(mdl.config, "sampling_rate", 16000))
            return self._post_audio(arr, sr, apply_stretch=True)
        return None

    def preview_speaker(self, spk: str):
        self.update_settings({"speaker": spk})
        ru_name = SPEAKER_SAMPLE_NAMES.get(spk, spk)
        sample = f"Привет! Меня зовут {ru_name}. Это проверка моего голоса для озвучки текста."
        self.speak_text(sample, save_history=False)

    def cycle_speakers(self):
        if self.is_speaking:
            self.stop_speaking()
            time.sleep(0.15)
        model_id = self.active_model
        speakers = (
            KOKORO_SPEAKERS if model_id == "kokoro"
            else SILERO_SPEAKERS if model_id == "silero"
            else QWEN_SPEAKERS
        )

        def run_cycle():
            self.is_speaking = True
            self.stop_event.clear()
            dev_idx = self._resolve_device_index()
            try:
                for spk in speakers:
                    if self.stop_event.is_set():
                        break
                    self.speaker = spk
                    self.ensure_model()
                    ru_name = SPEAKER_SAMPLE_NAMES.get(spk, spk)
                    text = f"Привет, я {ru_name}. Проверка голоса."
                    with self.model_lock:
                        if self.stop_event.is_set():
                            break
                        res = self._synthesize_chunk(text, model_id, spk)
                        self.last_used = time.time()
                    if res is None or self.stop_event.is_set():
                        continue
                    audio, sr = res
                    sd.play(audio, sr, device=dev_idx)
                    while sd.get_stream().active:
                        if self.stop_event.is_set():
                            sd.stop()
                            break
                        time.sleep(0.05)
                    time.sleep(0.25)
            except Exception as e:
                print(f"Cycle speakers error: {e}", flush=True)
            finally:
                self.is_speaking = False
                self._save_settings()

        threading.Thread(target=run_cycle, daemon=True).start()

    def speak_clipboard(self):
        try:
            text = pyperclip.paste() or ""
        except Exception:
            text = ""
        if text.strip():
            self.speak_text(text)
        return text

    def speak_text(self, text: str, save_history: bool = True):
        text = (text or "").strip()
        if not text:
            return
        if self.is_speaking:
            self.stop_speaking()
            time.sleep(0.15)

        chunks = split_into_chunks(text, strip_urls=self.strip_urls, max_chars=120)
        if not chunks:
            return

        if save_history:
            self.history.insert(0, {
                "text": text[:500],
                "speaker": f"{self.active_model}:{self.speaker}",
                "time": datetime.now().strftime("%H:%M:%S"),
            })
            self.history = self.history[:self.history_limit]

        dev_idx = self._resolve_device_index()

        def run_pipeline():
            self.is_speaking = True
            self.is_paused = False
            self.stop_event.clear()
            audio_q: queue.Queue = queue.Queue(maxsize=6)

            def producer():
                try:
                    self.ensure_model()
                    for chunk in chunks:
                        if self.stop_event.is_set():
                            break
                        with self.model_lock:
                            if self.stop_event.is_set():
                                break
                            res = self._synthesize_chunk(chunk, self.active_model, self.speaker)
                            self.last_used = time.time()
                        if res is None:
                            continue
                        while not self.stop_event.is_set():
                            try:
                                audio_q.put(res, timeout=0.2)
                                break
                            except queue.Full:
                                continue
                except Exception as e:
                    print(f"TTS error: {e}", flush=True)
                finally:
                    audio_q.put(None)

            threading.Thread(target=producer, daemon=True).start()

            try:
                while not self.stop_event.is_set():
                    try:
                        item = audio_q.get(timeout=0.2)
                    except queue.Empty:
                        continue
                    if item is None:
                        break
                    audio, sr = item
                    while self.is_paused and not self.stop_event.is_set():
                        time.sleep(0.05)
                    if self.stop_event.is_set():
                        break
                    sd.play(audio, sr, device=dev_idx)
                    while sd.get_stream().active:
                        if self.stop_event.is_set() or self.is_paused:
                            sd.stop()
                            break
                        time.sleep(0.05)
                    while self.is_paused and not self.stop_event.is_set():
                        time.sleep(0.05)
            finally:
                self.is_speaking = False
                self.is_paused = False

        threading.Thread(target=run_pipeline, daemon=True).start()

    def export_wav(self, text: str) -> str:
        import wave
        text = (text or "").strip()
        if not text:
            return ""
        chunks = split_into_chunks(text, strip_urls=self.strip_urls, max_chars=120)
        if not chunks:
            return ""
        self.ensure_model()
        parts = []
        sr_out = 24000
        with self.model_lock:
            for chunk in chunks:
                res = self._synthesize_chunk(chunk, self.active_model, self.speaker)
                if res is not None:
                    arr, sr_out = res
                    parts.append(arr)
            self.last_used = time.time()
        if not parts:
            return ""
        full_audio = np.concatenate(parts)
        pcm = np.clip(full_audio * 32767.0, -32768, 32767).astype(np.int16)
        dl_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        os.makedirs(dl_dir, exist_ok=True)
        out_path = os.path.join(dl_dir, f"Voicey_{datetime.now().strftime('%Y%m%d_%H%M%S')}.wav")
        with wave.open(out_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr_out)
            wf.writeframes(pcm.tobytes())
        return out_path

    def _copy_selection(self) -> str:
        user32 = ctypes.windll.user32
        INPUT_KEYBOARD = 1
        KEYEVENTF_KEYUP = 0x0002
        VK_CONTROL = 0x11
        VK_C = 0x43

        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", ctypes.wintypes.LONG), ("dy", ctypes.wintypes.LONG),
                ("mouseData", ctypes.wintypes.DWORD), ("dwFlags", ctypes.wintypes.DWORD),
                ("time", ctypes.wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]

        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [
                ("wVk", ctypes.wintypes.WORD), ("wScan", ctypes.wintypes.WORD),
                ("dwFlags", ctypes.wintypes.DWORD), ("time", ctypes.wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]

        class _INPUTunion(ctypes.Union):
            _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]

        class INPUT(ctypes.Structure):
            _fields_ = [("type", ctypes.wintypes.DWORD), ("union", _INPUTunion)]

        def send_key(vk, flags=0):
            inp = INPUT(
                type=INPUT_KEYBOARD,
                union=_INPUTunion(ki=KEYBDINPUT(wVk=vk, wScan=user32.MapVirtualKeyW(vk, 0), dwFlags=flags, time=0, dwExtraInfo=None)),
            )
            user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))

        try:
            old_clip = pyperclip.paste()
        except Exception:
            old_clip = ""

        try:
            pyperclip.copy("")
        except Exception:
            pass
        time.sleep(0.05)

        send_key(VK_CONTROL, 0)
        send_key(VK_C, 0)
        time.sleep(0.04)
        send_key(VK_C, KEYEVENTF_KEYUP)
        send_key(VK_CONTROL, KEYEVENTF_KEYUP)

        new_clip = ""
        for _ in range(15):
            time.sleep(0.03)
            try:
                val = pyperclip.paste()
                if val and val.strip():
                    new_clip = val
                    break
            except Exception:
                pass

        if new_clip:
            print(f"Copied selection: {len(new_clip)} chars", flush=True)
            return new_clip

        print("No text selected (clipboard unchanged).", flush=True)
        if old_clip:
            try:
                pyperclip.copy(old_clip)
            except Exception:
                pass
        return ""

    def _play_chime(self, soft: bool = False):
        wav = os.path.join(VOICEY_DIR, "backend", "chime_soft.wav" if soft else "chime.wav")
        if os.path.exists(wav):
            try:
                winsound.PlaySound(wav, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            except Exception:
                pass

    def on_hotkey(self):
        now = time.time()
        if now - self._last_hotkey_ts < 0.35:
            return
        self._last_hotkey_ts = now
        if self.audio_feedback:
            self._play_chime(soft=False)
        if self.is_speaking:
            self.stop_speaking()
            return

        def worker():
            text = self._copy_selection()
            if text.strip():
                self.speak_text(text)

        threading.Thread(target=worker, daemon=True).start()

    def _win_hotkey_loop(self):
        user32 = ctypes.windll.user32
        WH_KEYBOARD_LL = 13
        WM_KEYDOWN = 0x0100
        WM_SYSKEYDOWN = 0x0104
        WM_KEYUP = 0x0101
        WM_SYSKEYUP = 0x0105

        class KBDLLHOOKSTRUCT(ctypes.Structure):
            _fields_ = [
                ("vkCode", ctypes.wintypes.DWORD),
                ("scanCode", ctypes.wintypes.DWORD),
                ("flags", ctypes.wintypes.DWORD),
                ("time", ctypes.wintypes.DWORD),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]

        HOOKPROC = ctypes.WINFUNCTYPE(
            ctypes.c_longlong, ctypes.c_int, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM
        )
        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, ctypes.wintypes.HINSTANCE, ctypes.wintypes.DWORD]
        user32.SetWindowsHookExW.restype = ctypes.wintypes.HHOOK
        user32.CallNextHookEx.argtypes = [ctypes.wintypes.HHOOK, ctypes.c_int, ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM]
        user32.CallNextHookEx.restype = ctypes.c_longlong
        user32.UnhookWindowsHookEx.argtypes = [ctypes.wintypes.HHOOK]
        user32.UnhookWindowsHookEx.restype = ctypes.wintypes.BOOL

        def ll_keyboard_proc(nCode, wParam, lParam):
            if nCode >= 0 and not self.recording_hotkey:
                kb = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                if kb.flags & 0x10:
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)
                is_down = wParam in (WM_KEYDOWN, WM_SYSKEYDOWN)
                is_up = wParam in (WM_KEYUP, WM_SYSKEYUP)
                if kb.vkCode == self.hotkey_vk:
                    ctrl_ok = (not self.hotkey_ctrl) or bool(user32.GetAsyncKeyState(0x11) & 0x8000)
                    alt_ok = (not self.hotkey_alt) or bool(user32.GetAsyncKeyState(0x12) & 0x8000)
                    shift_ok = (not self.hotkey_shift) or bool(user32.GetAsyncKeyState(0x10) & 0x8000)
                    if ctrl_ok and alt_ok and shift_ok:
                        if is_up:
                            threading.Thread(target=self.on_hotkey, daemon=True).start()
                        if is_down or is_up:
                            return 1
            return user32.CallNextHookEx(None, nCode, wParam, lParam)

        self._hook_cb = HOOKPROC(ll_keyboard_proc)
        hook_id = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._hook_cb, None, 0)
        msg = ctypes.wintypes.MSG()
        try:
            while not self._exiting and user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        finally:
            if hook_id:
                user32.UnhookWindowsHookEx(hook_id)

    def _find_ui_hwnd(self):
        if self._ui_proc is None or self._ui_proc.poll() is not None:
            return None
        user32 = ctypes.windll.user32
        found_hwnd = []

        @ctypes.WINFUNCTYPE(ctypes.wintypes.BOOL, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)
        def enum_cb(hwnd, _):
            if user32.GetWindowTextLengthW(hwnd) > 0:
                buf = ctypes.create_unicode_buffer(64)
                user32.GetWindowTextW(hwnd, buf, 64)
                if buf.value.strip().lower() == "voicey":
                    cls_buf = ctypes.create_unicode_buffer(64)
                    user32.GetClassNameW(hwnd, cls_buf, 64)
                    if "WindowsForms" in cls_buf.value:
                        found_hwnd.append(hwnd)
                        return False
            return True

        user32.EnumWindows(enum_cb, 0)
        return found_hwnd[0] if found_hwnd else None

    def _focus_hwnd(self, hwnd):
        user32 = ctypes.windll.user32
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        else:
            user32.ShowWindow(hwnd, 5)  # SW_SHOW
        fg = user32.GetForegroundWindow()
        cur_tid = ctypes.windll.kernel32.GetCurrentThreadId()
        fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        if fg_tid and fg_tid != cur_tid:
            user32.AttachThreadInput(cur_tid, fg_tid, True)
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            user32.AttachThreadInput(cur_tid, fg_tid, False)
        else:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)

    def _send_ui_cmd(self, cmd: str) -> bool:
        if self._ui_proc is None or self._ui_proc.poll() is not None:
            return False
        try:
            with socket.create_connection(("127.0.0.1", 47834), timeout=0.5) as s:
                s.sendall(cmd.encode("utf-8"))
            return True
        except Exception:
            return False

    def toggle_ui(self):
        with self._ui_lock:
            if self._send_ui_cmd("toggle"):
                return
        self.open_ui()

    def open_ui(self, hidden: bool = False):
        with self._ui_lock:
            if not hidden and self._send_ui_cmd("show"):
                return
            if self._ui_proc is not None and self._ui_proc.poll() is None:
                return

            if time.time() - self._last_ui_launch < 4.0:
                return
            self._last_ui_launch = time.time()

            url = f"http://127.0.0.1:{PORT}/?v={int(time.time())}"
            bg = "#ffffff" if self.theme == "light" else "#111113"
            pyw = self._get_pythonw()
            ui_script = os.path.join(VOICEY_DIR, "backend", "ui_window.py")
            if os.path.exists(pyw) and os.path.exists(ui_script):
                args = [pyw, ui_script, url, bg]
                if hidden:
                    args.append("--hidden")
                self._ui_proc = subprocess.Popen(args)
                return
            if not hidden:
                os.startfile(url)

    def _create_tray_image(self):
        tray_path = os.path.join(VOICEY_DIR, "backend", "voicey_tray.png")
        if os.path.exists(tray_path):
            return Image.open(tray_path).convert("RGBA")
        img = Image.new("RGBA", (64, 64), (15, 23, 42, 255))
        d = ImageDraw.Draw(img)
        d.ellipse([6, 6, 58, 58], fill=(56, 189, 248, 255))
        d.polygon([(18, 26), (26, 26), (36, 18), (36, 46), (26, 38), (18, 38)], fill=(15, 23, 42, 255))
        return img

    def quit_app(self):
        self._exiting = True
        self.stop_speaking()
        self._send_ui_cmd("quit")
        if self._ui_proc is not None and self._ui_proc.poll() is None:
            try:
                self._ui_proc.terminate()
            except Exception:
                pass
        if self.icon is not None:
            self.icon.stop()
        os._exit(0)


backend = VoiceyBackend()
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SpeakReq(BaseModel):
    text: str


class SpeakerReq(BaseModel):
    speaker: str


class ModelReq(BaseModel):
    model_id: str


class HotkeyReq(BaseModel):
    vk: int
    ctrl: bool = False
    alt: bool = False
    shift: bool = False
    label: str


class BoolReq(BaseModel):
    enabled: bool


class ReplayReq(BaseModel):
    idx: int


@app.get("/api/show")
def api_show():
    backend.open_ui()
    return {"ok": True}


@app.get("/api/status")
def api_status():
    return backend.get_status()


@app.get("/api/devices")
def api_devices():
    return backend.get_output_devices()


@app.get("/api/models")
def api_models():
    return backend.get_models()


@app.post("/api/models/download")
def api_models_download(req: ModelReq):
    backend.download_model(req.model_id)
    return {"ok": True}


@app.post("/api/models/delete")
def api_models_delete(req: ModelReq):
    backend.delete_model(req.model_id)
    return {"ok": True}


@app.post("/api/settings")
def api_settings(patch: dict):
    backend.update_settings(patch)
    return {"ok": True}


@app.post("/api/speak")
def api_speak(req: SpeakReq):
    backend.speak_text(req.text)
    return {"ok": True}


@app.post("/api/speak_clipboard")
def api_speak_clipboard():
    txt = backend.speak_clipboard()
    return {"text": txt}


@app.post("/api/stop")
def api_stop():
    backend.stop_speaking()
    return {"ok": True}


@app.post("/api/pause")
def api_pause():
    backend.toggle_pause()
    return {"paused": backend.is_paused}


@app.post("/api/export_wav")
def api_export_wav(req: SpeakReq):
    path = backend.export_wav(req.text)
    return {"path": path}


@app.post("/api/preview")
def api_preview(req: SpeakerReq):
    backend.preview_speaker(req.speaker)
    return {"ok": True}


@app.post("/api/cycle_speakers")
def api_cycle_speakers():
    backend.cycle_speakers()
    return {"ok": True}


@app.post("/api/hotkey")
def api_hotkey(req: HotkeyReq):
    backend.set_hotkey(req.vk, req.ctrl, req.alt, req.shift, req.label)
    backend.recording_hotkey = False
    return {"ok": True}


@app.post("/api/hotkey/recording")
def api_hotkey_recording(req: BoolReq):
    backend.recording_hotkey = req.enabled
    return {"ok": True}


@app.post("/api/unload")
def api_unload():
    backend.unload_model()
    return {"ok": True}


@app.get("/api/history")
def api_history():
    return backend.history


@app.post("/api/history/clear")
def api_history_clear():
    backend.history.clear()
    return {"ok": True}


@app.post("/api/replay")
def api_replay(req: ReplayReq):
    if 0 <= req.idx < len(backend.history):
        backend.speak_text(backend.history[req.idx]["text"])
    return {"ok": True}


@app.post("/api/open_folder")
def api_open_folder():
    subprocess.Popen(["explorer.exe", VOICEY_DIR])
    return {"ok": True}


@app.post("/api/open_log")
def api_open_log():
    log_path = os.path.join(VOICEY_DIR, "voicey.log")
    if os.path.exists(log_path):
        subprocess.Popen(["notepad.exe", log_path])
    else:
        subprocess.Popen(["explorer.exe", VOICEY_DIR])
    return {"ok": True}


class UrlReq(BaseModel):
    url: str


@app.post("/api/open_url")
def api_open_url(req: UrlReq):
    if req.url.startswith("https://") or req.url.startswith("http://"):
        import webbrowser
        webbrowser.open(req.url)
    return {"ok": True}


@app.middleware("http")
async def no_cache_middleware(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


if os.path.isdir(DIST_DIR):
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="static")


def run_server():
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    headless = "--headless" in sys.argv
    threading.Thread(target=run_server, daemon=True).start()
    threading.Thread(target=backend._idle_watcher, daemon=True).start()
    threading.Thread(target=backend._win_hotkey_loop, daemon=True).start()
    threading.Thread(target=backend.ensure_model, daemon=True).start()

    if headless:
        while not backend._exiting:
            time.sleep(0.5)
    else:
        time.sleep(0.25)
        backend.open_ui(hidden=backend.start_hidden)

        menu = pystray.Menu(
            pystray.MenuItem("Показать / Свернуть Voicey", lambda icon, item: backend.toggle_ui(), default=True),
            pystray.MenuItem("Озвучить буфер обмена", lambda icon, item: backend.speak_clipboard()),
            pystray.MenuItem("Стоп", lambda icon, item: backend.stop_speaking()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Выгрузить модель", lambda icon, item: backend.unload_model()),
            pystray.MenuItem("Выход", lambda icon, item: backend.quit_app()),
        )
        backend.icon = pystray.Icon("Voicey", backend._create_tray_image(), "Voicey", menu)
        backend.icon.run()
