import React from "react";

interface SettingsGroupProps {
  title?: string;
  description?: string;
  children: React.ReactNode;
}

export const SettingsGroup: React.FC<SettingsGroupProps> = ({
  title,
  description,
  children,
}) => {
  return (
    <div className="space-y-2">
      {title && (
        <div className="px-1">
          <h2 className="text-[11px] font-semibold text-ink-3 uppercase tracking-wider">
            {title}
          </h2>
          {description && (
            <p className="text-xs text-ink-3 mt-1">{description}</p>
          )}
        </div>
      )}
      <div className="bg-wash/35 border border-line/80 rounded-2xl overflow-visible shadow-xs">
        <div className="divide-y divide-line/70">{children}</div>
      </div>
    </div>
  );
};
