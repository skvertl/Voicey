import React, { useEffect, useState } from "react";
import { Play, Clipboard, Square, Pause, Download, Volume2, Shuffle, RefreshCw, X } from "lucide-react";
import { SettingsGroup } from "../../ui/SettingsGroup";
import { SettingContainer } from "../../ui/SettingContainer";
import { Button } from "../../ui/Button";
import { Dropdown, type DropdownOption } from "../../ui/Dropdown";
import { Slider } from "../../ui/Slider";
import { voiceyApi, type OutputDevice, type VoiceyStatus } from "@/lib/voiceyBridge";
import { useVoiceyI18n } from "@/i18n/voiceyI18n";

const KOKORO_SPEAKERS: DropdownOption[] = [
  { value: "sveta", label: "Sveta — женский (основной)" },
  { value: "masha", label: "Masha — женский" },
  { value: "dima", label: "Dima — мужской" },
];

const SILERO_SPEAKERS: DropdownOption[] = [
  { value: "xenia", label: "Xenia — женский (естественный)" },
  { value: "baya", label: "Baya — женский (мягкий)" },
  { value: "kseniya", label: "Kseniya — женский (чёткий)" },
  { value: "aidar", label: "Aidar — мужской" },
  { value: "eugene", label: "Eugene — мужской (спокойный)" },
];

const QWEN_SPEAKERS: DropdownOption[] = [
  { value: "ryan", label: "Ryan — мужской, спокойный" },
  { value: "aiden", label: "Aiden — мужской" },
  { value: "dylan", label: "Dylan — мужской" },
  { value: "eric", label: "Eric — мужской" },
  { value: "serena", label: "Serena — женский" },
  { value: "vivian", label: "Vivian — женский" },
  { value: "sohee", label: "Sohee — женский" },
  { value: "ono_anna", label: "Ono Anna — женский" },
  { value: "uncle_fu", label: "Uncle Fu — мужской" },
];

const LANGUAGE_OPTIONS: DropdownOption[] = [
  { value: "auto", label: "Авто (Русский + English)" },
  { value: "russian", label: "Только Русский" },
  { value: "english", label: "Только English" },
];

interface GeneralSettingsProps {
  status: VoiceyStatus;
  onPatch: (patch: Partial<VoiceyStatus>) => void;
  onStatusRefresh: () => void;
}

export const GeneralSettings: React.FC<GeneralSettingsProps> = ({
  status,
  onPatch,
  onStatusRefresh,
}) => {
  const { t } = useVoiceyI18n();
  const languageOptions: DropdownOption[] = [
    { value: "auto", label: t("advanced.langAuto") },
    { value: "russian", label: t("advanced.langRu") },
    { value: "english", label: t("advanced.langEn") },
  ];
  const [text, setText] = useState("");
  const [recordingKey, setRecordingKey] = useState(false);
  const [devices, setDevices] = useState<OutputDevice[]>([]);
  const [exporting, setExporting] = useState(false);
  const [exportedMsg, setExportedMsg] = useState("");
  const [dragging, setDragging] = useState(false);

  const loadDevices = async () => {
    try {
      setDevices(await voiceyApi.getDevices());
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadDevices();
  }, []);

  const speakerOptions =
    status.model === "kokoro"
      ? KOKORO_SPEAKERS
      : status.model === "silero"
        ? SILERO_SPEAKERS
        : QWEN_SPEAKERS;

  useEffect(() => {
    voiceyApi.setHotkeyRecording(recordingKey).catch(() => {});
    if (!recordingKey) return;
    const handleKeyDown = async (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();
      if (e.key === "Escape") {
        setRecordingKey(false);
        return;
      }
      if (["Control", "Shift", "Alt"].includes(e.key)) return;
      const vk =
        e.key === "Meta"
          ? e.location === 2
            ? 0x5c
            : 0x5b
          : e.keyCode || e.which;
      const parts: string[] = [];
      if (e.ctrlKey) parts.push("Ctrl");
      if (e.altKey) parts.push("Alt");
      if (e.shiftKey) parts.push("Shift");
      const keyName =
        vk === 0x5d || e.key === "ContextMenu"
          ? "Menu (0x5D)"
          : vk === 0x5c
            ? "Right Win (0x5C)"
            : vk === 0x5b
              ? "Left Win (0x5B)"
              : e.key === " "
                ? "Space"
                : e.key.length === 1
                  ? e.key.toUpperCase()
                  : e.key;
      parts.push(keyName);
      setRecordingKey(false);
      await voiceyApi.setHotkey(vk, e.ctrlKey, e.altKey, e.shiftKey, parts.join("+"));
      onStatusRefresh();
    };
    window.addEventListener("keydown", handleKeyDown, true);
    return () => window.removeEventListener("keydown", handleKeyDown, true);
  }, [recordingKey, onStatusRefresh]);

  const deviceOptions: DropdownOption[] = devices.map((d) => ({
    value: d.name,
    label: d.label,
  }));

  return (
    <div className="max-w-3xl w-full mx-auto space-y-6">
      <SettingsGroup title={t("general.ttsGroup")}>
        <div
          className={`px-4 py-3.5 space-y-3 transition-colors ${dragging ? "bg-logo-primary/10" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={async (e) => {
            e.preventDefault();
            setDragging(false);
            const file = e.dataTransfer.files?.[0];
            if (file && /\.(txt|md|log|csv|json)$/i.test(file.name)) {
              const content = await file.text();
              setText(content);
            }
          }}
        >
          <div className="relative">
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder={`${t("general.placeholder")} (${t("general.dropHint")})`}
              rows={4}
              className="w-full rounded-xl border border-line bg-background/80 px-3.5 py-2.5 pr-8 text-sm text-text placeholder:text-ink-3 focus:outline-none focus:border-logo-primary resize-y select-text transition-colors"
            />
            {text.length > 0 && (
              <button
                type="button"
                onClick={() => setText("")}
                className="absolute right-2.5 top-2.5 p-1 rounded-md text-ink-3 hover:text-text hover:bg-wash cursor-pointer"
                aria-label="Clear"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="primary"
                size="md"
                onClick={() => voiceyApi.speakText(text)}
                disabled={!text.trim()}
                className="flex items-center gap-1.5"
              >
                <Play className="w-3.5 h-3.5" />
                {t("general.speak")}
              </Button>
              <Button
                variant="secondary"
                size="md"
                onClick={async () => {
                  const clip = await voiceyApi.speakClipboard();
                  if (clip) setText(clip);
                }}
                className="flex items-center gap-1.5"
              >
                <Clipboard className="w-3.5 h-3.5" />
                {t("general.fromClipboard")}
              </Button>
              <Button
                variant="secondary"
                size="md"
                disabled={!text.trim() || exporting}
                onClick={async () => {
                  setExporting(true);
                  setExportedMsg("");
                  try {
                    const res = await voiceyApi.exportWav(text);
                    if (res.path) {
                      setExportedMsg(t("general.exported"));
                      setTimeout(() => setExportedMsg(""), 3500);
                    }
                  } finally {
                    setExporting(false);
                  }
                }}
                className="flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5" />
                {t("general.exportWav")}
              </Button>
              {status.speaking && (
                <>
                  <Button
                    variant="secondary"
                    size="md"
                    onClick={() => voiceyApi.pauseSpeaking()}
                    className="flex items-center gap-1.5"
                  >
                    {status.paused ? <Play className="w-3.5 h-3.5" /> : <Pause className="w-3.5 h-3.5" />}
                    {status.paused ? t("general.resume") : t("general.pause")}
                  </Button>
                  <Button
                    variant="secondary"
                    size="md"
                    onClick={() => voiceyApi.stopSpeaking()}
                    className="flex items-center gap-1.5 text-error"
                  >
                    <Square className="w-3.5 h-3.5" />
                    {t("general.stop")}
                  </Button>
                </>
              )}
            </div>
            <div className="flex items-center gap-3">
              {exportedMsg && (
                <span className="text-xs text-moss font-medium">{exportedMsg}</span>
              )}
              {text.length > 0 && (
                <span className="text-[11px] font-mono text-ink-3 tabular-nums">
                  {text.length}
                </span>
              )}
            </div>
          </div>
        </div>
      </SettingsGroup>

      <SettingsGroup title={t("nav.general")}>
        <SettingContainer
          title={t("general.hotkey")}
          description={t("general.hotkeyDesc")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <button
            type="button"
            onClick={() => setRecordingKey(true)}
            className={`px-3 py-1.5 rounded-md border text-xs font-mono cursor-pointer transition-colors ${
              recordingKey
                ? "border-logo-primary bg-logo-primary/20 text-text animate-pulse"
                : "border-line bg-wash hover:border-line-strong text-text"
            }`}
          >
            {recordingKey ? t("general.hotkeyPress") : status.hotkey_label}
          </button>
        </SettingContainer>

        <SettingContainer
          title={t("advanced.langMode")}
          description={t("advanced.langModeDesc")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <Dropdown
            options={languageOptions}
            selectedValue={status.language_mode}
            onSelect={(v) =>
              onPatch({ language_mode: v as "auto" | "russian" | "english" })
            }
          />
        </SettingContainer>
      </SettingsGroup>

      <SettingsGroup title={t("general.voiceGroup")}>
        <SettingContainer
          title={t("general.speaker")}
          description={t("general.speakerDesc")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <div className="flex flex-wrap items-center gap-2">
            <Dropdown
              options={speakerOptions}
              selectedValue={status.speaker}
              onSelect={(v) => onPatch({ speaker: v })}
            />
            <Button
              variant="secondary"
              size="sm"
              onClick={() => voiceyApi.previewSpeaker(status.speaker)}
              className="flex items-center gap-1"
            >
              <Volume2 className="w-3.5 h-3.5" />
              {t("general.preview")}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => voiceyApi.cycleSpeakers()}
              className="flex items-center gap-1"
            >
              <Shuffle className="w-3.5 h-3.5" />
              {t("general.cycleSpeakers")}
            </Button>
          </div>
        </SettingContainer>

        <Slider
          value={status.speed}
          onChange={(v) => onPatch({ speed: v })}
          min={0.1}
          max={2.0}
          step={0.05}
          label={t("general.speed")}
          description={t("general.speedDesc")}
          descriptionMode="tooltip"
          grouped={true}
          formatValue={(v) => `${v.toFixed(2)}x`}
        />

        <Slider
          value={status.volume}
          onChange={(v) => onPatch({ volume: v })}
          min={0}
          max={1}
          step={0.05}
          label={t("general.volume")}
          description={t("general.volumeDesc")}
          descriptionMode="tooltip"
          grouped={true}
          formatValue={(v) => `${Math.round(v * 100)}%`}
        />

        <SettingContainer
          title={t("general.outputDevice")}
          description={t("general.outputDeviceDesc")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <div className="flex items-center gap-1.5">
            <Dropdown
              options={deviceOptions}
              selectedValue={status.output_device}
              onSelect={(v) => onPatch({ output_device: v })}
              placeholder={t("general.defaultDevice")}
            />
            <Button variant="ghost" size="sm" onClick={loadDevices} title={t("general.outputDevice")}>
              <RefreshCw className="w-3.5 h-3.5" />
            </Button>
          </div>
        </SettingContainer>
      </SettingsGroup>
    </div>
  );
};
