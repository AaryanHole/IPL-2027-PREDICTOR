import { useState, type ReactNode } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, Database, Info } from "lucide-react";
import { METRIC_EXPLANATIONS, type MetricDefinition } from "../data/metricExplanations";

export type DataSourceMode =
  | "HISTORICAL DATA"
  | "HISTORICAL REPLAY"
  | "SIMULATED DATA"
  | "PERIODIC SCORECARD"
  | "LIVE DATA"
  | "VERIFIED SQUAD";

const SOURCE_STYLES: Record<DataSourceMode, string> = {
  "HISTORICAL DATA": "border-[#E3E8EF] bg-[#F8FAFC] text-[#475569]",
  "HISTORICAL REPLAY": "border-amber-200 bg-amber-50 text-[#B45309]",
  "SIMULATED DATA": "border-blue-200 bg-blue-50 text-[#2563EB]",
  "PERIODIC SCORECARD": "border-violet-200 bg-violet-50 text-[#7C3AED]",
  "LIVE DATA": "border-emerald-200 bg-emerald-50 text-[#15803D]",
  "VERIFIED SQUAD": "border-[#B8DCD7] bg-[#EAF2F0] text-[#0F766E]",
};

/** Clearly distinguishes actual, historical, verified, periodic, and simulated data. */
export function DataSourceLabel({ mode, note }: { mode: DataSourceMode; note?: string }) {
  return (
    <span
      title={note}
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[10px] font-semibold tracking-wide ${SOURCE_STYLES[mode]}`}
    >
      <Database className="h-3 w-3 opacity-80" aria-hidden="true" />
      {mode}
    </span>
  );
}

/** Shows small-sample / model confidence clearly. */
export function ConfidenceIndicator({ level }: { level: "high" | "medium" | "low" | "insufficient" | string }) {
  const norm = level.toLowerCase();
  const styles =
    norm === "high"
      ? "border-emerald-200 bg-emerald-50 text-[#15803D]"
      : norm === "medium"
      ? "border-blue-200 bg-blue-50 text-[#2563EB]"
      : norm === "low"
      ? "border-amber-200 bg-amber-50 text-[#B45309]"
      : "border-red-200 bg-red-50 text-[#B91C1C]";
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[10px] font-medium capitalize ${styles}`}>
      {norm}
    </span>
  );
}

/** Displays sample size with automatic warning tint on thin samples. */
export function SampleSizeIndicator({ count, unit = "balls", minReliable = 60 }: { count: number; unit?: string; minReliable?: number }) {
  const thin = count < minReliable;
  return (
    <span
      title={thin ? `Small sample (< ${minReliable} ${unit}) — interpret cautiously.` : `Adequate sample (${count.toLocaleString()} ${unit}).`}
      className={`inline-flex items-center gap-1 text-[11px] tabular-nums ${thin ? "text-[#B45309]" : "text-[#475569]"}`}
    >
      <span>{count.toLocaleString()} {unit}</span>
      {thin && <span className="text-[10px] font-medium">(thin)</span>}
    </span>
  );
}

/** Accessible inline tooltip button explaining any technical metric in plain English. */
export function MetricInfoTooltip({ metricKey, def }: { metricKey?: string; def?: MetricDefinition }) {
  const [open, setOpen] = useState(false);
  const info = def ?? (metricKey ? METRIC_EXPLANATIONS[metricKey] : undefined);
  if (!info) return null;

  return (
    <span className="relative inline-flex items-center">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        onBlur={() => setOpen(false)}
        aria-label={`Explain ${info.label}`}
        aria-expanded={open}
        className="ml-1 inline-flex h-4 w-4 items-center justify-center rounded-full text-[#64748B] hover:bg-[#EAF2F0] hover:text-[#0F766E]"
      >
        <Info className="h-3.5 w-3.5" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute left-0 top-6 z-40 w-72 rounded-lg border border-[#E3E8EF] bg-white p-3 text-left text-[11px] font-normal normal-case leading-relaxed text-[#17212F] shadow-lg"
        >
          <span className="block font-semibold text-[#17212F]">{info.label}</span>
          <span className="mt-0.5 block text-[10px] font-medium text-[#0F766E]">{info.technicalTerm}</span>
          <span className="mt-1.5 block text-[#475569]">{info.measures}</span>
          <span className="mt-1 block text-[#64748B]">{info.interpretation}</span>
        </span>
      )}
    </span>
  );
}

/** Compact card explaining a single metric in plain English (for guides & methodology drawers). */
export function MetricExplanation({ metricKey, def }: { metricKey?: string; def?: MetricDefinition }) {
  const info = def ?? (metricKey ? METRIC_EXPLANATIONS[metricKey] : undefined);
  if (!info) return null;

  return (
    <div className="rounded-lg border border-[#E3E8EF] bg-white p-3.5 space-y-1.5 text-xs">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold text-[#17212F]">{info.label}</span>
        <span className="rounded bg-[#EAF2F0] px-1.5 py-0.5 text-[10px] font-medium text-[#0F766E]">{info.technicalTerm}</span>
      </div>
      <p className="text-[#475569] leading-relaxed">{info.measures}</p>
      <p className="text-[#64748B] leading-relaxed"><strong className="text-[#17212F]">How it works:</strong> {info.calculation}</p>
      <p className="text-[#64748B] leading-relaxed"><strong className="text-[#17212F]">How to read it:</strong> {info.interpretation}</p>
      <p className="text-[11px] text-[#B45309]"><strong className="font-semibold">Limitation:</strong> {info.limitation}</p>
    </div>
  );
}

/** Subtle caption under a chart explaining what it shows and how to interpret it. */
export function ChartExplanation({ text, source }: { text: string; source?: string }) {
  return (
    <p className="mt-2.5 text-[11px] leading-relaxed text-[#64748B]">
      {text}
      {source && <span className="ml-1.5 text-[#94A3B8]">· Source: {source}</span>}
    </p>
  );
}

/** Expandable progressive-disclosure section for methodology & technical details. */
export function MethodologyPanel({ title = "Methodology & how to read these numbers", children, defaultOpen = false }: { title?: string; children: ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section className="rounded-2xl border border-violet-200/70 bg-gradient-to-r from-[#F5F3FF]/85 via-[#EFF6FF]/85 to-[#ECFDF5]/85">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center justify-between rounded-xl px-4 py-3 text-left text-xs font-semibold text-[#17212F] hover:bg-[#F8FAFC]"
      >
        <span className="flex items-center gap-2">
          <Info className="h-3.5 w-3.5 text-[#0F766E]" aria-hidden="true" />
          {title}
        </span>
        {open ? <ChevronUp className="h-4 w-4 text-[#64748B]" /> : <ChevronDown className="h-4 w-4 text-[#64748B]" />}
      </button>
      {open && <div className="border-t border-[#E8EDF2] px-4 py-3.5 text-xs text-[#475569] space-y-2">{children}</div>}
    </section>
  );
}

/** Restrained pale-amber limitation notice communicating uncertainty clearly. */
export function LimitationNotice({ title = "Important limitation", children }: { title?: string; children: ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-[#78350F]">
      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#B45309]" aria-hidden="true" />
      <div>
        <span className="font-semibold text-[#B45309]">{title}: </span>
        <span>{children}</span>
      </div>
    </div>
  );
}
