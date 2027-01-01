import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";

interface DeltaRow {
  team: string;
  elo_only_prob: number;
  squad_aware_prob: number;
  delta_pp: number;
  squad_strength: number;
  elo_regressed_2027: number;
  squad_adjusted_elo: number;
}

export default function UpdatedPredictionsPage() {
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getUpdatedPredictions().then(setData).catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorView message={error} />;
  if (!data) return <LoadingView label="Loading Phase 7 squad-aware predictions..." />;

  const sim = data.simulation_comparison_50k as { n_simulations: number; delta_comparison: DeltaRow[] };
  const mc = data.model_comparison as { selected_model: string; models: Record<string, { oof_2022_2025: { log_loss: number }; holdout_2026: { log_loss: number; roc_auc: number } }> };

  const chartData = sim.delta_comparison.map((r) => ({
    team: r.team,
    "Elo-Only %": +(r.elo_only_prob * 100).toFixed(2),
    "Squad-Aware %": +(r.squad_aware_prob * 100).toFixed(2),
  }));

  return (
    <div className="space-y-6">
      <div className="panel">
        <h2 className="text-lg font-semibold text-white">Updated IPL 2027 Championship Estimates — Elo-Only vs Squad-Aware</h2>
        <p className="mb-4 text-xs text-slate-400">
          50,000 simulated seasons per model under the illustrative 70-match schedule (official 2027 schedule not yet published).
        </p>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="team" stroke="#cbd5e1" />
              <YAxis stroke="#94a3b8" tickFormatter={(v) => `${v}%`} />
              <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="Elo-Only %" fill="#64748b" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Squad-Aware %" fill="#38bdf8" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-3">Shift Table (n = {sim.n_simulations.toLocaleString()} runs)</h3>
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 text-left">Team</th>
              <th className="py-2 text-right">Squad Str</th>
              <th className="py-2 text-right">Elo-Only %</th>
              <th className="py-2 text-right">Squad-Aware %</th>
              <th className="py-2 text-right">Shift (pp)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {sim.delta_comparison.map((r) => (
              <tr key={r.team}>
                <td className="py-2 font-semibold text-white">{r.team}</td>
                <td className="py-2 text-right text-slate-300">{r.squad_strength.toFixed(2)}</td>
                <td className="py-2 text-right text-slate-400">{(r.elo_only_prob * 100).toFixed(2)}%</td>
                <td className="py-2 text-right font-semibold text-sky-400">{(r.squad_aware_prob * 100).toFixed(2)}%</td>
                <td className={`py-2 text-right font-medium ${r.delta_pp >= 0 ? "text-emerald-400" : "text-rose-400"}`}>
                  {r.delta_pp >= 0 ? "+" : ""}{r.delta_pp.toFixed(2)} pp
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-2">Chronological Model Comparison (A–D)</h3>
        <p className="text-xs text-slate-400 mb-3">
          Lowest 2022–2025 OOF Log Loss: <code className="text-sky-400">{mc.selected_model}</code> (while <code>A_elo_baseline</code> remained strongest on locked 2026 holdout).
        </p>
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 text-left">Model</th>
              <th className="py-2 text-right">OOF 2022–25 Log Loss</th>
              <th className="py-2 text-right">Locked 2026 Log Loss</th>
              <th className="py-2 text-right">Locked 2026 AUC</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {Object.entries(mc.models).map(([name, m]) => (
              <tr key={name}>
                <td className="py-2 font-medium text-white">{name}</td>
                <td className="py-2 text-right text-slate-300">{m.oof_2022_2025.log_loss.toFixed(5)}</td>
                <td className="py-2 text-right text-amber-400">{m.holdout_2026.log_loss.toFixed(5)}</td>
                <td className="py-2 text-right text-sky-400">{m.holdout_2026.roc_auc.toFixed(4)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
