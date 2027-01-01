import type { ReactNode } from "react";
import { DataSourceLabel, type DataSourceMode } from "./ExplanationSystem";

export function PageHeader({
  group,
  title,
  description,
  sourceMode,
  actions,
}: {
  group: string;
  title: string;
  description: string;
  sourceMode?: DataSourceMode;
  actions?: ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-col gap-3 border-b border-slate-800/80 pb-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <div className="flex items-center gap-2 text-[11px] font-medium text-slate-400">
          <span>{group}</span>
          <span aria-hidden="true">/</span>
          <span className="text-slate-200">{title}</span>
          {sourceMode && <DataSourceLabel mode={sourceMode} />}
        </div>
        <h2 className="mt-1 text-xl font-semibold tracking-tight text-white">{title}</h2>
        <p className="mt-0.5 text-xs text-slate-400">{description}</p>
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </header>
  );
}
