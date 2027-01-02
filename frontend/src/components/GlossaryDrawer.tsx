import { BookOpen, X } from "lucide-react";
import { METRIC_LIST } from "../data/metricExplanations";
import { MetricExplanation } from "./ExplanationSystem";

export function GlossaryDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end" role="dialog" aria-modal="true" aria-label="Cricket Analytics Glossary">
      <div className="fixed inset-0 bg-[#17212F]/35" onClick={onClose} aria-hidden="true" />
      <div className="relative z-10 flex h-full w-full max-w-md flex-col border-l border-[#E3E8EF] bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-[#E3E8EF] px-5 py-4">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[#0F766E]" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-[#17212F]">Metrics & Methodology Glossary</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close glossary"
            className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#F3F5F7] hover:text-[#17212F]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto bg-[#F3F5F7] p-4 space-y-3">
          <p className="text-xs text-[#64748B]">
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
