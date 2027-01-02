import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { ChartExplanation, MetricInfoTooltip } from "../components/ExplanationSystem";

export default function ModelInsightsPage() {
  const [perf, setPerf] = useState<Record<string, unknown> | null>(null);
  const [lims, setLims] = useState<{ predictive_signal_note: string; limitations: string[] } | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getModelsPerformance(), api.getModelsLimitations()])
      .then(([p, l]) => {
        setPerf(p);
        setLims(l);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorView message={error} />;
  if (!perf || !lims) return <LoadingView label="Loading model insights..." />;

  const cv = perf.cv_results_2022_2025 as Record<string, { aggregate_oof_2022_2025: { log_loss: number; brier_score: number; roc_auc: number; accuracy: number; ece: number } }>;
  const hold = perf.locked_holdout_2026 as Record<string, { uncalibrated: { log_loss: number; brier_score: number; roc_auc: number; accuracy: number; ece: number } }>;

  const chartData = Object.keys(cv).map((name) => ({
    model: name,
    "OOF 2022–25 LogLoss": cv[name].aggregate_oof_2022_2025.log_loss,
    "Holdout 2026 LogLoss": hold[name].uncalibrated.log_loss,
  }));

  return (
    <div className="space-y-6">
      <div className="panel">
        <h2 className="text-lg font-semibold text-white">Model Comparison — Expanding-Window CV vs Locked 2026 Holdout</h2>
        <p className="mb-4 text-xs text-slate-400">
          Selected model: <code className="text-sky-400">{String(perf.selected_model)}</code> (chosen strictly by lowest 2022–2025 OOF Log Loss, zero peeking at 2026).
        </p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="model" stroke="#cbd5e1" />
              <YAxis domain={[0.68, 0.72]} stroke="#94a3b8" />
              <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="OOF 2022–25 LogLoss" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Holdout 2026 LogLoss" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <ChartExplanation
          text="Lower Log Loss indicates better probability accuracy. The 2026 holdout season remained strictly locked during model selection to prevent overfitting."
          source="Phase 3 Chronological Validation"
        />
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-3">Verified Phase 3 Metrics Table</h3>
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 text-left">Model</th>
              <th className="py-2 text-right">
                <span className="inline-flex items-center justify-end">
                  Validation Log Loss <MetricInfoTooltip metricKey="log_loss" />
                </span>
              </th>
              <th className="py-2 text-right">
                <span className="inline-flex items-center justify-end">
                  Validation Brier <MetricInfoTooltip metricKey="brier_score" />
                </span>
              </th>
              <th className="py-2 text-right">Val AUC</th>
              <th className="py-2 text-right">2026 LogLoss</th>
              <th className="py-2 text-right">2026 AUC</th>
              <th className="py-2 text-right">2026 Acc</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {Object.keys(cv).map((name) => (
              <tr key={name}>
                <td className="py-2 font-medium text-white">{name}</td>
                <td className="py-2 text-right text-slate-300">{cv[name].aggregate_oof_2022_2025.log_loss.toFixed(5)}</td>
                <td className="py-2 text-right text-slate-300">{cv[name].aggregate_oof_2022_2025.brier_score.toFixed(5)}</td>
                <td className="py-2 text-right text-slate-400">{cv[name].aggregate_oof_2022_2025.roc_auc.toFixed(4)}</td>
                <td className="py-2 text-right font-semibold text-amber-400">{hold[name].uncalibrated.log_loss.toFixed(5)}</td>
                <td className="py-2 text-right text-sky-400">{hold[name].uncalibrated.roc_auc.toFixed(4)}</td>
                <td className="py-2 text-right text-slate-300">{(hold[name].uncalibrated.accuracy * 100).toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel space-y-2">
        <h3 className="text-sm font-semibold text-white">Scientific Honesty & Limitations</h3>
        <p className="text-xs text-sky-300">{lims.predictive_signal_note}</p>
        <ul className="list-disc pl-5 space-y-1 text-xs text-slate-400">
          {lims.limitations.map((l) => <li key={l}>{l}</li>)}
        </ul>
      </div>
    </div>
  );
}
