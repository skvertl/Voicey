import React from "react";
import { SettingsGroup } from "../../ui/SettingsGroup";
import { SettingContainer } from "../../ui/SettingContainer";
import { Button } from "../../ui/Button";
import { Dropdown, type DropdownOption } from "../../ui/Dropdown";
import { voiceyApi } from "@/lib/voiceyBridge";
import {
  APP_LANGUAGE_OPTIONS,
  type AppLang,
  useVoiceyI18n,
} from "@/i18n/voiceyI18n";

interface AboutSettingsProps {
  theme: "system" | "dark" | "light";
  onThemeChange: (t: "system" | "dark" | "light") => void;
  appLanguage: AppLang;
  onAppLanguageChange: (lang: AppLang) => void;
}

export const AboutSettings: React.FC<AboutSettingsProps> = ({
  theme,
  onThemeChange,
  appLanguage,
  onAppLanguageChange,
}) => {
  const { t } = useVoiceyI18n();

  const themeOptions: DropdownOption[] = [
    { value: "system", label: t("about.theme.system") },
    { value: "light", label: t("about.theme.light") },
    { value: "dark", label: t("about.theme.dark") },
  ];

  return (
    <div className="max-w-3xl w-full mx-auto space-y-6">
      <SettingsGroup title={t("about.title")}>
        <SettingContainer
          title={t("about.language.title")}
          description={t("about.language.description")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <Dropdown
            options={APP_LANGUAGE_OPTIONS}
            selectedValue={appLanguage}
            onSelect={(v) => onAppLanguageChange(v as AppLang)}
          />
        </SettingContainer>

        <SettingContainer
          title={t("about.theme.title")}
          description={t("about.theme.description")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <Dropdown
            options={themeOptions}
            selectedValue={theme}
            onSelect={(v) => onThemeChange(v as "system" | "dark" | "light")}
          />
        </SettingContainer>

        <SettingContainer
          title={t("about.version.title")}
          description={t("about.version.description")}
          grouped={true}
        >
          <span className="text-sm font-mono">v0.4.2</span>
        </SettingContainer>

        <SettingContainer
          title={t("about.sourceCode.title")}
          description={t("about.sourceCode.description")}
          grouped={true}
        >
          <Button
            variant="secondary"
            size="md"
            onClick={() => voiceyApi.openUrl("https://github.com/skvertl/Voicey")}
          >
            {t("about.sourceCode.button")}
          </Button>
        </SettingContainer>

        <SettingContainer
          title={t("about.appData.title")}
          description={t("about.appData.description")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <div className="flex items-center gap-3">
            <span className="text-xs font-mono text-ink-3 hidden sm:inline">
              D:\Voicey
            </span>
            <Button
              variant="secondary"
              size="md"
              onClick={() => voiceyApi.openFolder()}
            >
              {t("about.appData.button")}
            </Button>
          </div>
        </SettingContainer>

        <SettingContainer
          title={t("about.logs.title")}
          description={t("about.logs.description")}
          descriptionMode="tooltip"
          grouped={true}
        >
          <Button
            variant="secondary"
            size="md"
            onClick={() => voiceyApi.openLog()}
          >
            {t("about.logs.button")}
          </Button>
        </SettingContainer>
      </SettingsGroup>

      <SettingsGroup title={t("about.ack.title")}>
        <SettingContainer
          title={t("about.ack.tts.title")}
          description={t("about.ack.tts.description")}
          grouped={true}
          layout="stacked"
        >
          <div className="text-sm text-ink-3">{t("about.ack.tts.details")}</div>
        </SettingContainer>

        <SettingContainer
          title={t("about.ack.ui.title")}
          description={t("about.ack.ui.description")}
          grouped={true}
          layout="stacked"
        >
          <div className="text-sm text-ink-3">{t("about.ack.ui.details")}</div>
        </SettingContainer>
      </SettingsGroup>
    </div>
  );
};
