import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { Check, ChevronDown, Pause, Play, Square } from "lucide-react";
import "./App.css";
import { Sidebar, type SidebarSection } from "./components/Sidebar";
import { GeneralSettings } from "./components/settings/general/GeneralSettings";
import { ModelsSettings } from "./components/settings/models/ModelsSettings";
import { HistorySettings } from "./components/settings/history/HistorySettings";
import { AdvancedSettings } from "./components/settings/advanced/AdvancedSettings";
import { AboutSettings } from "./components/settings/about/AboutSettings";
import {
  voiceyApi,
  type ModelId,
  type ModelInfo,
  type VoiceyStatus,
} from "@/lib/voiceyBridge";
import {
  type AppLang,
  setVoiceyLanguage,
  useVoiceyI18n,
} from "@/i18n/voiceyI18n";

function App() {
  const { t } = useVoiceyI18n();
  const [currentSection, setCurrentSection] =
    useState<SidebarSection>("general");
  const [status, setStatus] = useState<VoiceyStatus>({
    speaking: false,
    paused: false,
    loaded: false,
    loading: false,
    model: "kokoro",
    speaker: "sveta",
    speed: 1.0,
    volume: 1.0,
    output_device: "default",
    language_mode: "auto",
    hotkey_label: "Menu (0x5D)",
    autostart: false,
    start_hidden: false,
    unload_timeout: 300,
    audio_feedback: false,
    read_numbers: true,
    strip_urls: true,
    history_limit: 20,
    custom_words: {},
    theme: "dark",
    app_language: "ru",
    label: "Загрузка...",
  });
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [modelMenuOpen, setModelMenuOpen] = useState(false);
  const modelMenuRef = useRef<HTMLDivElement>(null);
  const settingsScrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (status.theme === "system") {
      document.documentElement.removeAttribute("data-theme");
    } else {
      document.documentElement.setAttribute("data-theme", status.theme);
    }
  }, [status.theme]);

  useLayoutEffect(() => {
    settingsScrollRef.current?.scrollTo({ top: 0 });
  }, [currentSection]);

  const poll = useCallback(async () => {
    try {
      const [st, mdlList] = await Promise.all([
        voiceyApi.getStatus(),
        voiceyApi.getModels(),
      ]);
      setStatus(st);
      setModels(mdlList);
      if (st.app_language) {
        setVoiceyLanguage(st.app_language as AppLang);
      }
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    if (!modelMenuOpen) return;
    const onDown = (e: MouseEvent) => {
      if (modelMenuRef.current && !modelMenuRef.current.contains(e.target as Node)) {
        setModelMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [modelMenuOpen]);

  useEffect(() => {
    poll();
    const id = setInterval(poll, 700);
    return () => clearInterval(id);
  }, [poll]);

  const handlePatch = async (patch: Partial<VoiceyStatus>) => {
    setStatus((s) => ({ ...s, ...patch }));
    await voiceyApi.updateSettings(patch);
  };

  const handleSelectModel = async (id: ModelId) => {
    await handlePatch({ model: id });
  };

  const modelLabels: Record<ModelId, string> = {
    kokoro: "Kokoro-Ru",
    silero: "Silero v5",
    qwen_06b: "Qwen3-TTS 0.6B",
    qwen_17b: "Qwen3-TTS 1.7B",
  };

  const installedModels = models.filter((m) => m.installed);
  const activeModelName =
    models.find((m) => m.id === status.model)?.name || status.model;

  const isOverlay =
    typeof window !== "undefined" &&
    window.location.search.includes("overlay=1");

  const sectionTitleKey: Record<SidebarSection, string> = {
    general: "nav.general",
    history: "nav.history",
    models: "nav.models",
    advanced: "nav.advanced",
    about: "nav.about",
  };

  if (isOverlay) {
    document.documentElement.style.background = "transparent";
    document.body.style.background = "transparent";
    return (
      <div className="h-screen w-screen flex items-center justify-between gap-3 px-4 bg-[#141416] border border-logo-primary/45 rounded-full select-none text-text overflow-hidden">
        <div className="flex items-center gap-2 min-w-0">
          <span
            className={`w-2.5 h-2.5 rounded-full shrink-0 ${
              status.paused ? "bg-warning" : "bg-logo-primary animate-pulse"
            }`}
          />
          <span className="text-xs font-medium truncate">
            {status.paused ? t("general.pause") : activeModelName}
          </span>
        </div>
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={() => voiceyApi.pauseSpeaking()}
            className="p-1.5 rounded-full hover:bg-wash text-ink-2 hover:text-text cursor-pointer"
            title={status.paused ? t("general.resume") : t("general.pause")}
          >
            {status.paused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
          </button>
          <button
            type="button"
            onClick={() => voiceyApi.stopSpeaking()}
            className="p-1.5 rounded-full hover:bg-error-wash text-error cursor-pointer"
            title={t("general.stop")}
          >
            <Square className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="h-screen flex select-none bg-background text-text overflow-hidden">
      <Sidebar
        activeSection={currentSection}
        onSectionChange={setCurrentSection}
      />
      <div className="flex-1 flex flex-col min-w-0">
        {/* Voicey Top Header Bar */}
        <header className="h-12 shrink-0 px-5 border-b border-line/80 bg-wash/20 flex items-center justify-between gap-4">
          <h1 className="text-sm font-semibold text-text truncate">
            {t(sectionTitleKey[currentSection])}
          </h1>
          <div ref={modelMenuRef} className="relative flex items-center gap-2.5 text-xs">
            <button
              type="button"
              onClick={() => setModelMenuOpen((v) => !v)}
              title={t("header.selectModel")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-wash hover:bg-line/40 border border-line/80 text-ink-2 hover:text-text transition-colors cursor-pointer"
            >
              <span
                className={`inline-block w-2 h-2 rounded-full shrink-0 ${
                  status.speaking
                    ? "bg-logo-primary animate-pulse"
                    : status.loaded
                      ? "bg-moss"
                      : "bg-ink-3"
                }`}
              />
              <span className="truncate max-w-[260px]">
                {status.speaking
                  ? `${t("status.speaking")} (${activeModelName} • ${status.speaker})...`
                  : status.loading
                    ? `${t("status.loading")} ${activeModelName}...`
                    : status.loaded
                      ? `${t("status.ready")} • ${activeModelName} (${status.speaker})`
                      : `${t("status.sleeping")} • ${activeModelName}`}
              </span>
              <ChevronDown className="w-3.5 h-3.5 text-ink-3 shrink-0" />
            </button>

            {modelMenuOpen && (
              <div className="absolute right-0 top-10 z-40 w-64 rounded-xl border border-line-strong bg-background p-1.5 shadow-xl">
                <div className="px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-3">
                  {t("header.selectModel")}
                </div>
                <div className="max-h-64 overflow-y-auto space-y-0.5">
                  {installedModels.map((m) => (
                    <button
                      type="button"
                      key={m.id}
                      onClick={() => {
                        handleSelectModel(m.id);
                        setModelMenuOpen(false);
                      }}
                      className={`w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg text-left text-xs transition-colors cursor-pointer ${
                        m.id === status.model
                          ? "bg-logo-primary/18 text-text font-medium"
                          : "hover:bg-wash text-ink-2 hover:text-text"
                      }`}
                    >
                      <span className="truncate">{m.name}</span>
                      {m.id === status.model && (
                        <Check className="w-3.5 h-3.5 text-logo-primary shrink-0" />
                      )}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </header>

        <div
          ref={settingsScrollRef}
          className="flex-1 flex flex-col overflow-y-auto"
        >
          <div className="flex-1 flex flex-col items-center p-5 pb-8 gap-4">
            {currentSection === "general" && (
              <GeneralSettings
                status={status}
                onPatch={handlePatch}
                onStatusRefresh={poll}
              />
            )}
            {currentSection === "models" && (
              <ModelsSettings onSelectModel={handleSelectModel} />
            )}
            {currentSection === "history" && <HistorySettings />}
            {currentSection === "advanced" && (
              <AdvancedSettings status={status} onPatch={handlePatch} />
            )}
            {currentSection === "about" && (
              <AboutSettings
                theme={status.theme}
                onThemeChange={(themeVal) => handlePatch({ theme: themeVal })}
                appLanguage={status.app_language}
                onAppLanguageChange={(lang) => {
                  setVoiceyLanguage(lang);
                  handlePatch({ app_language: lang });
                }}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
