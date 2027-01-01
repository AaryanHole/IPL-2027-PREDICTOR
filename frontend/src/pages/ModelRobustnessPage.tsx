import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";

export default function ModelRobustnessPage() {
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getRobustness().then(setData).catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorView message={error} />;
  if (!data) return <LoadingView label="Loading Phase 8 robustness & uncertainty diagnostics..." />;

  const diag = data.diagnostics_and_models as {
    correlation_elo_vs_squad_diff: number;
    season_raw_auc_signal: { season_year: number; raw_elo_auc: number; raw_squad_auc: number }[];
    models_A_to_G: Record<string, { oof_2022_2025: { log_loss: number; brier_score: number; roc_auc: number }; holdout_2026: { log_loss: number; roc_auc: number }; holdout_2026_auc_ci95?: { auc_ci95_low: number; auc_ci95_high: number; auc_half_width: number } }>;
    training_window_sensitivity_pre2026: { training_window_seasons: string | number; log_loss: number; roc_auc: number }[];
    recommendation_rationale: string;
  };
  const unc = data.uncertainty_decomposition as {
    team: string;
    elo_only_prob: number;
    squad_aware_prob: number;
    mc_sampling_half_width_pp: number;
    total_scenario_spread_pp: number;
    total_uncertainty_low_pct: number;
    total_uncertainty_high_pct: number;
    explanation: string;
  }[];
  const pert = data.squad_component_perturbation as { component: string; weight: number; delta_pp: number }[];

  const uncChart = unc.map((r) => ({
    team: r.team,
    "MC Sampling ±pp": +(r.mc_sampling_half_width_pp * 2).toFixed(2),
    "Total Scenario Spread (pp)": r.total_scenario_spread_pp,
  }));

  return (
    <div className="space-y-6">
      <div className="panel space-y-2">
        <h2 className="text-lg font-semibold text-white">Model Robustness &amp; Generalization Diagnostics</h2>
        <p className="text-xs text-slate-400">
          Correlation(Elo diff, Squad diff) = <strong className="text-sky-400">{diag.correlation_elo_vs_squad_diff}</strong>. {diag.recommendation_rationale}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="panel">
          <h3 className="text-sm font-semibold text-white mb-3">Raw Signal AUC by Season (Elo vs Squad Strength)</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={diag.season_raw_auc_signal}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="season_year" stroke="#cbd5e1" />
                <YAxis domain={[0.3, 0.75]} stroke="#94a3b8" />
                <ReferenceLine y={0.5} stroke="#ef4444" strokeDasharray="4 4" />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Line type="monotone" dataKey="raw_elo_auc" name="Elo AUC" stroke="#38bdf8" strokeWidth={2.2} />
                <Line type="monotone" dataKey="raw_squad_auc" name="Squad AUC" stroke="#10b981" strokeWidth={2.2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <h3 className="text-sm font-semibold text-white mb-3">Sampling vs Total Uncertainty Spread (pp)</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={uncChart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="team" stroke="#cbd5e1" />
                <YAxis stroke="#94a3b8" tickFormatter={(v) => `${v}pp`} />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="MC Sampling ±pp" fill="#64748b" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Total Scenario Spread (pp)" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-white mb-3">Models A–G Comparison (with 2026 Bootstrap 95% AUC CIs)</h3>
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
            <tr>
              <th className="py-2 text-left">Model</th>
              <th className="py-2 text-right">OOF 2022–25 LL</th>
              <th className="py-2 text-right">Locked 2026 LL</th>
              <th className="py-2 text-right">2026 AUC</th>
              <th className="py-2 text-right">2026 Bootstrap 95% CI</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {Object.entries(diag.models_A_to_G).map(([name, m]) => (
              <tr key={name}>
                <td className="py-2 font-medium text-white">{name}</td>
                <td className="py-2 text-right text-slate-300">{m.oof_2022_2025.log_loss.toFixed(5)}</td>
                <td className="py-2 text-right text-amber-400">{m.holdout_2026.log_loss.toFixed(5)}</td>
                <td className="py-2 text-right text-sky-400">{m.holdout_2026.roc_auc.toFixed(4)}</td>
                <td className="py-2 text-right text-xs text-slate-400">
                  {m.holdout_2026_auc_ci95 ? `[${m.holdout_2026_auc_ci95.auc_ci95_low.toFixed(3)}, ${m.holdout_2026_auc_ci95.auc_ci95_high.toFixed(3)}]` : "—"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="panel">
          <h3 className="text-sm font-semibold text-white mb-2">Training Window Sensitivity (Pre-2026 Only)</h3>
          <table className="w-full text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-1.5 text-left">Window (seasons)</th>
                <th className="py-1.5 text-right">OOF Log Loss</th>
                <th className="py-1.5 text-right">OOF AUC</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {diag.training_window_sensitivity_pre2026.map((w) => (
                <tr key={String(w.training_window_seasons)}>
                  <td className="py-1.5 text-white">{String(w.training_window_seasons)}</td>
                  <td className="py-1.5 text-right text-slate-300">{w.log_loss.toFixed(5)}</td>
                  <td className="py-1.5 text-right text-sky-400">{w.roc_auc.toFixed(4)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="panel">
          <h3 className="text-sm font-semibold text-white mb-2">Squad Component Perturbation (+5 pts on RCB)</h3>
          <table className="w-full text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-1.5 text-left">Component</th>
                <th className="py-1.5 text-right">Weight</th>
                <th className="py-1.5 text-right">RCB Δ Champ Prob</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {pert.map((p) => (
                <tr key={p.component}>
                  <td className="py-1.5 text-white">{p.component.replace("_", " ")}</td>
                  <td className="py-1.5 text-right text-slate-400">{(p.weight * 100).toFixed(0)}%</td>
                  <td className="py-1.5 text-right text-emerald-400">{p.delta_pp >= 0 ? "+" : ""}{p.delta_pp.toFixed(2)} pp</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="panel space-y-2">
        <h3 className="text-sm font-semibold text-white">Team-Level Explainability &amp; Plausible Ranges</h3>
        <div className="grid grid-cols-1 gap-2 md:grid-cols-2 text-xs text-slate-300">
          {unc.slice(0, 6).map((r) => (
            <div key={r.team} className="rounded-xl border border-slate-800 bg-navy-950/60 p-3">
              <div className="font-semibold text-sky-400 mb-0.5">{r.team} · [{r.total_uncertainty_low_pct.toFixed(2)}%–{r.total_uncertainty_high_pct.toFixed(2)}%]</div>
              <p className="text-slate-400">{r.explanation}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
