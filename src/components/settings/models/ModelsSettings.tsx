import React, { useEffect, useMemo, useRef, useState } from "react";
import { CircleHelp, RefreshCw, Search, Trash2, X } from "lucide-react";
import { Radio } from "@/components/ui/Radio";
import { Button } from "@/components/ui/Button";
import { Dropdown, type DropdownOption } from "@/components/ui/Dropdown";
import { GradeChip, type GradeLetter } from "@/components/shared/GradeChip";
import { SpeedBars } from "@/components/shared/SpeedBars";
import { DownloadMark } from "@/components/shared/DownloadMark";
import { voiceyApi, type ModelId, type ModelInfo } from "@/lib/voiceyBridge";
import { useVoiceyI18n } from "@/i18n/voiceyI18n";

type SortKey = "quality" | "speed" | "size" | "name";

interface ModelsSettingsProps {
  onSelectModel: (id: ModelId) => void;
}

export const ModelsSettings: React.FC<ModelsSettingsProps> = ({
  onSelectModel,
}) => {
  const { t } = useVoiceyI18n();
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [query, setQuery] = useState("");
  const [sortBy, setSortBy] = useState<SortKey>("quality");
  const [legendOpen, setLegendOpen] = useState(false);
  const legendRef = useRef<HTMLDivElement>(null);

  const refresh = async () => {
    try {
      setModels(await voiceyApi.getModels());
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (!legendOpen) return;
    const onDown = (e: MouseEvent) => {
      if (legendRef.current && !legendRef.current.contains(e.target as Node)) {
        setLegendOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setLegendOpen(false);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [legendOpen]);

  const sortOptions: DropdownOption[] = [
    { value: "quality", label: t("models.sortQuality") },
    { value: "speed", label: t("models.sortSpeed") },
    { value: "size", label: t("models.sortSize") },
    { value: "name", label: t("models.sortName") },
  ];

  const { installed, available } = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = q
      ? models.filter(
          (m) =>
            m.name.toLowerCase().includes(q) ||
            m.description.toLowerCase().includes(q) ||
            m.language.toLowerCase().includes(q),
        )
      : [...models];

    filtered.sort((a, b) => {
      if (sortBy === "quality") return b.quality_score - a.quality_score;
      if (sortBy === "speed") return b.speed_bars - a.speed_bars || a.size_mb - b.size_mb;
      if (sortBy === "size") return a.size_mb - b.size_mb;
      return a.name.localeCompare(b.name);
    });

    return {
      installed: filtered.filter((m) => m.installed),
      available: filtered.filter((m) => !m.installed),
    };
  }, [models, query, sortBy]);

  const formatSize = (mb: number) =>
    mb >= 1000 ? `${(mb / 1024).toFixed(1)} GB` : `${mb} MB`;

  const gradeLetter = (grade: string): GradeLetter => {
    const ch = (grade || "B")[0] as GradeLetter;
    return ["A", "B", "C", "D", "F"].includes(ch) ? ch : "B";
  };

  const renderRow = (m: ModelInfo) => {
    const clickable = m.installed ? !m.active : !m.downloading;

    const handleRowClick = async () => {
      if (!clickable) return;
      if (m.installed) {
        onSelectModel(m.id);
      } else {
        await voiceyApi.downloadModel(m.id);
        refresh();
      }
    };

    return (
      <div
        key={m.id}
        onClick={handleRowClick}
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 72px 72px 72px 36px",
          alignItems: "center",
          gap: "8px",
        }}
        className={`group px-3 py-2.5 rounded-xl border transition-colors ${
          m.active
            ? "border-logo-primary/50 bg-logo-primary/12"
            : clickable
              ? "border-transparent hover:bg-wash cursor-pointer"
              : "border-transparent"
        }`}
      >
        <div className="flex items-center gap-3 min-w-0">
          {m.installed && (
            <div className="shrink-0">
              <Radio checked={m.active} />
            </div>
          )}
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium text-text truncate">
                {m.name}
              </span>
              <span className="px-2 py-0.5 rounded-full bg-wash text-[11px] font-medium text-ink-2 shrink-0">
                {m.language}
              </span>
              {m.active && (
                <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-moss-wash text-moss shrink-0">
                  {t("models.active")}
                </span>
              )}
            </div>
            {m.downloading ? (
              <div className="mt-1.5 flex items-center gap-2 max-w-[240px]">
                <div className="flex-1 h-1.5 bg-line rounded-full overflow-hidden">
                  <div
                    className="h-full bg-logo-primary transition-all"
                    style={{ width: `${Math.max(5, m.progress)}%` }}
                  />
                </div>
                <span className="text-xs font-mono text-ink-2 tabular-nums">
                  {m.progress}%
                </span>
              </div>
            ) : (
              <p className="text-xs text-ink-3 truncate mt-0.5">{m.description}</p>
            )}
          </div>
        </div>

        <div className="flex justify-center">
          <GradeChip letter={gradeLetter(m.quality_grade)} label={m.quality_grade} />
        </div>

        <div className="flex justify-center">
          <SpeedBars level={m.speed_bars} />
        </div>

        <div className="text-right text-xs font-mono text-ink-2 tabular-nums">
          {formatSize(m.size_mb)}
        </div>

        <div
          className="flex items-center justify-center"
          onClick={(e) => e.stopPropagation()}
        >
          {m.installed ? (
            !m.active && (
              <button
                type="button"
                onClick={async () => {
                  await voiceyApi.deleteModel(m.id);
                  refresh();
                }}
                title={t("models.delete")}
                className="flex items-center justify-center w-7 h-7 rounded-md text-ink-3 hover:text-error hover:bg-error-wash transition-colors cursor-pointer"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            )
          ) : m.downloading ? (
            <div className="size-[18px] rounded-full border-2 border-logo-primary border-t-transparent animate-spin" />
          ) : (
            <button
              type="button"
              onClick={async () => {
                await voiceyApi.downloadModel(m.id);
                refresh();
              }}
              title={t("models.download")}
              className="flex items-center justify-center w-7 h-7 rounded-md hover:bg-wash transition-colors cursor-pointer"
            >
              <DownloadMark accent />
            </button>
          )}
        </div>
      </div>
    );
  };

  const renderTableHeader = () => (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "1fr 72px 72px 72px 36px",
        alignItems: "center",
        gap: "8px",
      }}
      className="px-3 pb-1.5 border-b border-line text-xs font-medium text-ink-3 select-none"
    >
      <span>{t("models.colModel")}</span>
      <span className="text-center">{t("models.colQuality")}</span>
      <span className="text-center">{t("models.colSpeed")}</span>
      <span className="text-right">{t("models.colSize")}</span>
      <div ref={legendRef} className="relative flex items-center justify-center">
        <button
          type="button"
          onClick={() => setLegendOpen((v) => !v)}
          title={t("models.legendTitle")}
          className="flex items-center justify-center w-7 h-7 rounded-full text-ink-3 hover:text-text hover:bg-wash cursor-pointer"
        >
          <CircleHelp className="w-4 h-4" />
        </button>
        {legendOpen && (
          <div className="absolute right-0 top-7 z-30 w-72 rounded-xl border border-line-strong bg-background p-3.5 text-left text-xs shadow-xl space-y-2">
            <div className="font-semibold text-text">{t("models.legendTitle")}</div>
            <p className="text-ink-2 leading-relaxed">{t("models.legendQuality")}</p>
            <p className="text-ink-2 leading-relaxed">{t("models.legendSpeed")}</p>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="max-w-3xl w-full mx-auto space-y-5">
      {/* Search, sort & refresh toolbar */}
      <div className="flex items-center gap-2.5">
        <div className="flex items-center gap-2 flex-1 min-w-0 rounded-xl border border-line bg-wash/40 px-3 py-2 focus-within:border-logo-primary transition-colors">
          <Search className="w-4 h-4 text-ink-3 shrink-0" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("models.searchPlaceholder")}
            className="w-full min-w-0 bg-transparent text-xs text-text placeholder:text-ink-3 focus:outline-none select-text"
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery("")}
              className="text-ink-3 hover:text-text cursor-pointer shrink-0"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
        <div className="shrink-0">
          <Dropdown
            options={sortOptions}
            selectedValue={sortBy}
            onSelect={(v) => setSortBy(v as SortKey)}
          />
        </div>
        <Button variant="ghost" size="sm" onClick={refresh} className="shrink-0">
          <RefreshCw className="w-3.5 h-3.5" />
        </Button>
      </div>

      {installed.length === 0 && available.length === 0 && (
        <div className="rounded-2xl border border-line bg-wash/35 p-8 text-center text-sm text-ink-3">
          {t("models.noResults")}
        </div>
      )}

      {installed.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-ink-3 px-1">
            {t("models.installed")} ({installed.length})
          </h3>
          <div className="rounded-2xl border border-line/80 bg-wash/35 p-2 space-y-1">
            {renderTableHeader()}
            {installed.map(renderRow)}
          </div>
        </div>
      )}

      {available.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-[11px] font-semibold uppercase tracking-wider text-ink-3 px-1">
            {t("models.notInstalled")} ({available.length})
          </h3>
          <div className="rounded-2xl border border-line/80 bg-wash/35 p-2 space-y-1">
            {renderTableHeader()}
            {available.map(renderRow)}
          </div>
        </div>
      )}
    </div>
  );
};
