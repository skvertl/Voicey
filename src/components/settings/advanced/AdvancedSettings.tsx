import React, { useState } from "react";
import { Plus, X, Cpu } from "lucide-react";
import { SettingsGroup } from "../../ui/SettingsGroup";
import { SettingContainer } from "../../ui/SettingContainer";
import { ToggleSwitch } from "../../ui/ToggleSwitch";
import { Dropdown, type DropdownOption } from "../../ui/Dropdown";
import { Button } from "../../ui/Button";
import { voiceyApi, type VoiceyStatus } from "@/lib/voiceyBridge";
import { useVoiceyI18n } from "@/i18n/voiceyI18n";

const UNLOAD_OPTIONS: DropdownOption[] = [
  { value: "60", label: "Через 1 минуту" },
  { value: "300", label: "Через 5 минут" },
  { value: "900", label: "Через 15 минут" },
  { value: "0", label: "Никогда" },
];

const HISTORY_LIMIT_OPTIONS: DropdownOption[] = [
  { value: "5", label: "5 записей" },
  { value: "20", label: "20 записей" },
  { value: "50", label: "50 записей" },
  { value: "100", label: "100 записей" },
];

interface AdvancedSettingsProps {
  status: VoiceyStatus;
  onPatch: (patch: Partial<VoiceyStatus>) => void;
}

export const AdvancedSettings: React.FC<AdvancedSettingsProps> = ({
  status,
  onPatch,
}) => {
  const { t } = useVoiceyI18n();
  const [wordKey, setWordKey] = useState("");
  const [wordVal, setWordVal] = useState("");
  const unloadOptions: DropdownOption[] = [
    { value: "60", label: `1 ${t("advanced.min")}` },
    { value: "300", label: `5 ${t("advanced.min")}` },
    { value: "900", label: `15 ${t("advanced.min")}` },
    { value: "0", label: t("advanced.never") },
  ];

  const addCustomWord = () => {
    const k = wordKey.trim().toLowerCase();
    const v = wordVal.trim();
    if (!k || !v) return;
    onPatch({
      custom_words: { ...status.custom_words, [k]: v },
    });
    setWordKey("");
    setWordVal("");
  };

  const removeCustomWord = (k: string) => {
    const copy = { ...status.custom_words };
    delete copy[k];
    onPatch({ custom_words: copy });
  };

  return (
    <div className="max-w-3xl w-full mx-auto space-y-6">
      <SettingsGroup title={t("advanced.behaviorGroup")}>
        <ToggleSwitch
          checked={status.autostart}
          onChange={(v) => onPatch({ autostart: v })}
          label={t("advanced.autostart")}
          description={t("advanced.autostartDesc")}
          descriptionMode="tooltip"
          grouped={true}
        />
        <ToggleSwitch
          checked={status.start_hidden}
          onChange={(v) => onPatch({ start_hidden: v })}
          label={t("advanced.startHidden")}
          description={t("advanced.startHiddenDesc")}
          descriptionMode="tooltip"
          grouped={true}
        />
        <ToggleSwitch
          checked={status.audio_feedback}
          onChange={(v) => onPatch({ audio_feedback: v })}
          label={t("advanced.audioFeedback")}
          description={t("advanced.audioFeedbackDesc")}
          descriptionMode="tooltip"
          grouped={true}
        />
        <SettingContainer
          title={t("advanced.unloadTimeout")}
          description={t("advanced.unloadTimeoutDesc")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <div className="flex items-center gap-2">
            <Dropdown
              options={unloadOptions}
              selectedValue={String(status.unload_timeout)}
              onSelect={(v) => onPatch({ unload_timeout: parseInt(v, 10) })}
            />
            <Button
              variant="secondary"
              size="sm"
              onClick={() => voiceyApi.unloadModel()}
              disabled={!status.loaded}
              className="flex items-center gap-1"
            >
              <Cpu className="w-3.5 h-3.5" />
              {t("general.unload")}
            </Button>
          </div>
        </SettingContainer>
      </SettingsGroup>

      <SettingsGroup title={t("advanced.textGroup")}>
        <ToggleSwitch
          checked={status.read_numbers}
          onChange={(v) => onPatch({ read_numbers: v })}
          label={t("advanced.readNumbers")}
          description={t("advanced.readNumbersDesc")}
          descriptionMode="tooltip"
          grouped={true}
        />
        <ToggleSwitch
          checked={status.strip_urls}
          onChange={(v) => onPatch({ strip_urls: v })}
          label={t("advanced.stripUrls")}
          description={t("advanced.stripUrlsDesc")}
          descriptionMode="tooltip"
          grouped={true}
        />

        <div className="px-4 py-3 space-y-3">
          <div>
            <div className="text-sm font-medium text-text">{t("advanced.customWords")}</div>
            <div className="text-xs text-ink-3">
              {t("advanced.customWordsDesc")}
            </div>
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              value={wordKey}
              onChange={(e) => setWordKey(e.target.value)}
              placeholder={t("advanced.wordFrom")}
              className="flex-1 rounded-md border border-line bg-background px-2.5 py-1.5 text-xs text-text focus:outline-none focus:border-logo-primary select-text"
            />
            <input
              type="text"
              value={wordVal}
              onChange={(e) => setWordVal(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && addCustomWord()}
              placeholder={t("advanced.wordTo")}
              className="flex-1 rounded-md border border-line bg-background px-2.5 py-1.5 text-xs text-text focus:outline-none focus:border-logo-primary select-text"
            />
            <Button variant="secondary" size="sm" onClick={addCustomWord} className="flex items-center gap-1">
              <Plus className="w-3.5 h-3.5" />
              {t("advanced.add")}
            </Button>
          </div>
          <div className="flex flex-wrap gap-1.5 pt-1">
            {Object.entries(status.custom_words || {}).map(([k, v]) => (
              <span
                key={k}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-wash border border-line text-xs text-text"
              >
                <span className="font-mono text-ink-2">{k}</span>
                <span className="text-ink-3">→</span>
                <span>{v}</span>
                <button
                  type="button"
                  onClick={() => removeCustomWord(k)}
                  className="text-ink-3 hover:text-error cursor-pointer"
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
        </div>
      </SettingsGroup>

      <SettingsGroup title={t("nav.history")}>
        <SettingContainer
          title={t("advanced.historyLimit")}
          description={t("advanced.historyLimitDesc")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <Dropdown
            options={HISTORY_LIMIT_OPTIONS}
            selectedValue={String(status.history_limit)}
            onSelect={(v) => onPatch({ history_limit: parseInt(v, 10) })}
          />
        </SettingContainer>
      </SettingsGroup>
    </div>
  );
};
