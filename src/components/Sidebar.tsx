import React from "react";
import { ListMusic, Layers, SlidersHorizontal, BadgeInfo } from "lucide-react";
import VoiceyTextLogo, { VoiceyIcon } from "./icons/VoiceyLogo";
import { useVoiceyI18n } from "@/i18n/voiceyI18n";

export type SidebarSection = "general" | "history" | "models" | "advanced" | "about";

interface SectionItem {
  id: SidebarSection;
  labelKey: string;
  icon: React.ComponentType<any>;
}

const SECTIONS: SectionItem[] = [
  { id: "general", labelKey: "nav.general", icon: VoiceyIcon },
  { id: "history", labelKey: "nav.history", icon: ListMusic },
  { id: "models", labelKey: "nav.models", icon: Layers },
  { id: "advanced", labelKey: "nav.advanced", icon: SlidersHorizontal },
  { id: "about", labelKey: "nav.about", icon: BadgeInfo },
];

interface SidebarProps {
  activeSection: SidebarSection;
  onSectionChange: (section: SidebarSection) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeSection,
  onSectionChange,
}) => {
  const { t } = useVoiceyI18n();
  return (
    <div className="flex flex-col w-48 h-full border-e border-line/80 bg-wash/45 items-center px-2.5 select-none">
      <VoiceyTextLogo width={140} className="my-4 mx-1" />
      <div className="flex flex-col w-full items-center gap-1 pt-3 border-t border-line/70 flex-1">
        {SECTIONS.map((section) => {
          const Icon = section.icon;
          const isActive = activeSection === section.id;
          const label = t(section.labelKey);

          return (
            <button
              type="button"
              key={section.id}
              className={`flex gap-2.5 items-center px-3 py-2 w-full rounded-xl cursor-pointer transition-all text-left ${
                isActive
                  ? "bg-logo-primary/18 text-text border border-logo-primary/40 shadow-xs"
                  : "border border-transparent hover:bg-wash text-ink-2 hover:text-text"
              }`}
              onClick={() => onSectionChange(section.id)}
            >
              <Icon
                width={18}
                height={18}
                className={`shrink-0 transition-colors ${isActive ? "text-logo-primary" : ""}`}
              />
              <span className="text-sm font-medium truncate" title={label}>
                {label}
              </span>
            </button>
          );
        })}
      </div>
      <div className="w-full py-3 px-2 border-t border-line/60 flex items-center justify-between text-[11px] text-ink-3 font-mono">
        <span>Voicey</span>
        <span>v0.4.3</span>
      </div>
    </div>
  );
};
