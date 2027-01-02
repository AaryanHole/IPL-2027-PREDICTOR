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
    <header className="mb-6 flex flex-col gap-3 border-b border-indigo-200/50 pb-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-medium text-[#64748B]">
          <span>{group}</span>
          <span aria-hidden="true" className="text-[#94A3B8]">/</span>
          <span className="text-[#17212F]">{title}</span>
          {sourceMode && <DataSourceLabel mode={sourceMode} />}
        </div>
        <h2 className="mt-1 text-xl font-semibold tracking-tight text-[#17212F]">{title}</h2>
        <p className="mt-0.5 text-xs text-[#64748B]">{description}</p>
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </header>
  );
}
