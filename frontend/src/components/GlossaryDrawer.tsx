import { BookOpen, X } from "lucide-react";
import { METRIC_LIST } from "../data/metricExplanations";
import { MetricExplanation } from "./ExplanationSystem";

export function GlossaryDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-label="Cricket Analytics Glossary">
      <div className="fixed inset-0 bg-black/60" onClick={onClose} aria-hidden="true" />
      <div className="relative z-10 flex h-full w-full max-w-md flex-col border-l border-slate-800 bg-[#0c1322] shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-sky-400" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-white">Metrics & Methodology Glossary</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close glossary"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          <p className="text-xs text-slate-400">
            Plain-English explanations for every statistical metric used across the IPL 2027 Predictor platform.
          </p>
          {METRIC_LIST.map((def) => (
            <MetricExplanation key={def.key} def={def} />
          ))}
        </div>
      </div>
    </div>
  );
}
