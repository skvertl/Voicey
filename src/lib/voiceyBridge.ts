export type ModelId = string;

export interface VoiceyStatus {
  speaking: boolean;
  paused: boolean;
  loaded: boolean;
  loading: boolean;
  model: ModelId;
  speaker: string;
  speed: number;
  volume: number;
  output_device: string;
  language_mode: "auto" | "russian" | "english";
  hotkey_label: string;
  autostart: boolean;
  start_hidden: boolean;
  unload_timeout: number;
  audio_feedback: boolean;
  read_numbers: boolean;
  strip_urls: boolean;
  history_limit: number;
  custom_words: Record<string, string>;
  theme: "system" | "dark" | "light";
  app_language: "ru" | "en" | "de" | "es" | "uk" | "zh";
  label: string;
}

export interface ModelInfo {
  id: ModelId;
  name: string;
  description: string;
  language: string;
  size_mb: number;
  quality_grade: string;
  quality_score: number;
  speed_bars: number;
  installed: boolean;
  active: boolean;
  downloading: boolean;
  progress: number;
  error: string;
}

export interface OutputDevice {
  name: string;
  label: string;
}

export interface HistoryEntry {
  text: string;
  speaker: string;
  time: string;
}

const API_BASE =
  typeof window !== "undefined" && window.location.port === "47833"
    ? ""
    : "http://127.0.0.1:47833";

async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  return await res.json();
}

async function apiPost<T>(path: string, body?: Record<string, unknown>): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  return await res.json();
}

export const voiceyApi = {
  getStatus: () => apiGet<VoiceyStatus>("/api/status"),
  getDevices: () => apiGet<OutputDevice[]>("/api/devices"),
  getModels: () => apiGet<ModelInfo[]>("/api/models"),
  downloadModel: (modelId: ModelId) => apiPost("/api/models/download", { model_id: modelId }),
  deleteModel: (modelId: ModelId) => apiPost("/api/models/delete", { model_id: modelId }),
  updateSettings: (patch: Partial<VoiceyStatus>) => apiPost("/api/settings", patch as Record<string, unknown>),
  speakText: (text: string) => apiPost("/api/speak", { text }),
  speakClipboard: async () => {
    const data = await apiPost<{ text: string }>("/api/speak_clipboard");
    return data.text || "";
  },
  stopSpeaking: () => apiPost("/api/stop"),
  pauseSpeaking: () => apiPost<{ paused: boolean }>("/api/pause"),
  exportWav: (text: string) => apiPost<{ path: string }>("/api/export_wav", { text }),
  previewSpeaker: (speaker: string) => apiPost("/api/preview", { speaker }),
  cycleSpeakers: () => apiPost("/api/cycle_speakers"),
  setHotkey: (vk: number, ctrl: boolean, alt: boolean, shift: boolean, label: string) =>
    apiPost("/api/hotkey", { vk, ctrl, alt, shift, label }),
  setHotkeyRecording: (enabled: boolean) => apiPost("/api/hotkey/recording", { enabled }),
  unloadModel: () => apiPost("/api/unload"),
  getHistory: () => apiGet<HistoryEntry[]>("/api/history"),
  clearHistory: () => apiPost("/api/history/clear"),
  replayHistory: (idx: number) => apiPost("/api/replay", { idx }),
  openFolder: () => apiPost("/api/open_folder"),
  openLog: () => apiPost("/api/open_log"),
  openUrl: (url: string) => apiPost("/api/open_url", { url }),
};
