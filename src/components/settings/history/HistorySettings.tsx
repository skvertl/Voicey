import React, { useEffect, useState } from "react";
import { Play, Trash2 } from "lucide-react";
import { SettingsGroup } from "../../ui/SettingsGroup";
import { Button } from "../../ui/Button";
import { voiceyApi, type HistoryEntry } from "@/lib/voiceyBridge";
import { useVoiceyI18n } from "@/i18n/voiceyI18n";

export const HistorySettings: React.FC = () => {
  const { t } = useVoiceyI18n();
  const [items, setItems] = useState<HistoryEntry[]>([]);

  const load = () => voiceyApi.getHistory().then(setItems);

  useEffect(() => {
    load();
  }, []);

  const handleClear = async () => {
    await voiceyApi.clearHistory();
    setItems([]);
  };

  return (
    <div className="max-w-3xl w-full mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <span className="text-xs text-ink-3">
          {t("history.title")}
        </span>
        {items.length > 0 && (
          <Button
            variant="secondary"
            size="sm"
            onClick={handleClear}
            className="flex items-center gap-1"
          >
            <Trash2 className="w-3.5 h-3.5" />
            {t("history.clear")}
          </Button>
        )}
      </div>
      <SettingsGroup title={t("history.title")}>
        {items.length === 0 ? (
          <div className="px-4 py-6 text-center text-sm text-ink-3">
            {t("history.empty")}
          </div>
        ) : (
          <div className="divide-y divide-line">
            {items.map((item, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between gap-4 px-4 py-3"
              >
                <div className="min-w-0 flex-1">
                  <p className="text-sm text-text line-clamp-2 select-text">
                    {item.text}
                  </p>
                  <p className="text-xs text-ink-3 mt-1">
                    {item.time} • {item.speaker}
                  </p>
                </div>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => voiceyApi.replayHistory(idx)}
                  className="shrink-0 flex items-center gap-1"
                >
                  <Play className="w-3 h-3" />
                  {t("history.replay")}
                </Button>
              </div>
            ))}
          </div>
        )}
      </SettingsGroup>
    </div>
  );
};
