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
  "HISTORICAL DATA": "border-slate-700 bg-slate-800/80 text-slate-300",
  "HISTORICAL REPLAY": "border-amber-500/30 bg-amber-500/10 text-amber-300",
  "SIMULATED DATA": "border-sky-500/30 bg-sky-500/10 text-sky-300",
  "PERIODIC SCORECARD": "border-violet-500/30 bg-violet-500/10 text-violet-300",
  "LIVE DATA": "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
  "VERIFIED SQUAD": "border-teal-500/30 bg-teal-500/10 text-teal-300",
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
      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
      : norm === "medium"
      ? "border-sky-500/30 bg-sky-500/10 text-sky-300"
      : norm === "low"
      ? "border-amber-500/30 bg-amber-500/10 text-amber-300"
      : "border-rose-500/30 bg-rose-500/10 text-rose-300";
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
      className={`inline-flex items-center gap-1 text-[11px] tabular-nums ${thin ? "text-amber-300" : "text-slate-300"}`}
    >
      <span>{count.toLocaleString()} {unit}</span>
      {thin && <span className="text-[10px] font-medium opacity-90">(thin)</span>}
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
        className="ml-1 inline-flex h-4 w-4 items-center justify-center rounded-full text-slate-400 hover:bg-slate-800 hover:text-sky-300"
      >
        <Info className="h-3.5 w-3.5" />
      </button>
      {open && (
        <span
          role="tooltip"
          className="absolute left-0 top-6 z-40 w-72 rounded-lg border border-slate-700 bg-[#0b1120] p-3 text-left text-[11px] font-normal normal-case leading-relaxed text-slate-200 shadow-xl shadow-black/50"
        >
          <span className="block font-semibold text-white">{info.label}</span>
          <span className="mt-0.5 block text-[10px] text-sky-300">{info.technicalTerm}</span>
          <span className="mt-1.5 block text-slate-300">{info.measures}</span>
          <span className="mt-1 block text-slate-400">{info.interpretation}</span>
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
    <div className="rounded-lg border border-slate-800 bg-[#0b1120] p-3.5 space-y-1.5 text-xs">
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold text-white">{info.label}</span>
        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">{info.technicalTerm}</span>
      </div>
      <p className="text-slate-300 leading-relaxed">{info.measures}</p>
      <p className="text-slate-400 leading-relaxed"><strong className="text-slate-300">How it works:</strong> {info.calculation}</p>
      <p className="text-slate-400 leading-relaxed"><strong className="text-slate-300">How to read it:</strong> {info.interpretation}</p>
      <p className="text-[11px] text-amber-300/90"><strong className="text-amber-300">Limitation:</strong> {info.limitation}</p>
    </div>
  );
}

/** Subtle caption under a chart explaining what it shows and how to interpret it. */
export function ChartExplanation({ text, source }: { text: string; source?: string }) {
  return (
    <p className="mt-2.5 text-[11px] leading-relaxed text-slate-400">
      {text}
      {source && <span className="ml-1.5 text-slate-500">· Source: {source}</span>}
    </p>
  );
}

/** Expandable progressive-disclosure section for methodology & technical details. */
export function MethodologyPanel({ title = "Methodology & how to read these numbers", children, defaultOpen = false }: { title?: string; children: ReactNode; defaultOpen?: boolean }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <section className="rounded-xl border border-slate-800 bg-[#0e1526]">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        className="flex w-full items-center justify-between px-4 py-3 text-left text-xs font-semibold text-slate-200 hover:bg-slate-800/30 rounded-xl"
      >
        <span className="flex items-center gap-2">
          <Info className="h-3.5 w-3.5 text-sky-400" aria-hidden="true" />
          {title}
        </span>
        {open ? <ChevronUp className="h-4 w-4 text-slate-400" /> : <ChevronDown className="h-4 w-4 text-slate-400" />}
      </button>
      {open && <div className="border-t border-slate-800 px-4 py-3.5 text-xs text-slate-300 space-y-2">{children}</div>}
    </section>
  );
}

/** Restrained limitation banner communicating uncertainty without alarmism. */
export function LimitationNotice({ title = "Important limitation", children }: { title?: string; children: ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/25 bg-amber-500/5 px-3.5 py-2.5 text-xs text-amber-100/90">
      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" aria-hidden="true" />
      <div>
        <span className="font-semibold text-amber-300">{title}: </span>
        <span>{children}</span>
      </div>
    </div>
  );
}
