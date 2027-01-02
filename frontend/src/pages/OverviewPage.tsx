import { useEffect, useState } from "react";
import { AlertCircle, BarChart3, Calendar, ShieldCheck, Trophy } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Cell, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import type { OverviewResponse } from "../types/api";
import { ErrorView, LoadingView } from "../components/StateViews";
import { ChartExplanation, MethodologyPanel, MetricInfoTooltip } from "../components/ExplanationSystem";

export default function OverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getOverview().then(setData).catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorView message={error} />;
  if (!data) return <LoadingView label="Loading IPL 2027 overview..." />;

  const results = data.latest_simulation.team_results;
  const topTeam = results[0];
  const champChart = results.map((r) => ({
    team: r.team,
    champPct: +(r.champ_prob * 100).toFixed(2),
    playoffPct: +(r.playoff_prob * 100).toFixed(1),
    finalPct: +(r.final_prob * 100).toFixed(1),
    elo: r.elo_input,
  }));

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-[#78350F] flex items-start gap-2.5">
        <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-[#B45309]" />
        <span>
          <strong>Academic Baseline Disclaimer:</strong> {data.disclaimer} Selected model (<code>{data.selected_model}</code>) has modest predictive signal (2026 holdout AUC{" "}
          <strong>{data.selected_model_holdout_2026.roc_auc.toFixed(3)}</strong>).
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl p-5 pastel-blue">
          <div className="flex items-center justify-between">
            <span className="kpi-label">Top Baseline Contender</span>
            <Trophy className="h-4 w-4 text-[#2563EB]" />
          </div>
          <div className="kpi-value">{topTeam.team}</div>
          <p className="mt-1 text-xs text-[#475569]">{(topTeam.champ_prob * 100).toFixed(2)}% simulated title share</p>
        </div>

        <div className="rounded-2xl p-5 pastel-lavender">
          <div className="flex items-center justify-between">
            <span className="kpi-label">Historical Coverage</span>
            <Calendar className="h-4 w-4 text-[#7C3AED]" />
          </div>
          <div className="kpi-value">{data.historical_matches.toLocaleString()}</div>
          <p className="mt-1 text-xs text-[#475569]">{data.seasons_covered} seasons ({data.date_range.min.slice(0, 4)}–{data.date_range.max.slice(0, 4)})</p>
        </div>

        <div className="rounded-2xl p-5 pastel-mint">
          <div className="flex items-center justify-between">
            <span className="kpi-label inline-flex items-center">
              2026 Holdout Log Loss <MetricInfoTooltip metricKey="log_loss" />
            </span>
            <ShieldCheck className="h-4 w-4 text-[#0D9488]" />
          </div>
          <div className="kpi-value">{data.selected_model_holdout_2026.log_loss.toFixed(4)}</div>
          <p className="mt-1 text-xs text-[#475569]">Lower is better · Coin flip 0.6931</p>
        </div>

        <div className="rounded-2xl p-5 pastel-peach">
          <div className="flex items-center justify-between">
            <span className="kpi-label inline-flex items-center">
              Latest Simulation Runs <MetricInfoTooltip metricKey="monte_carlo" />
            </span>
            <BarChart3 className="h-4 w-4 text-[#D97706]" />
          </div>
          <div className="kpi-value">{data.latest_simulation.n_simulations.toLocaleString()}</div>
          <p className="mt-1 text-xs text-[#475569]">Illustrative 70-match schedule · seed {data.latest_simulation.seed}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl p-5 pastel-cyan">
          <h2 className="text-base font-semibold text-[#17212F]">Championship Probability Leaderboard (%)</h2>
          <p className="mb-4 text-xs text-[#64748B]">Scenario A — Historical Elo Baseline (α = 0.25 inter-season regression)</p>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={champChart} layout="vertical" margin={{ left: 8, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis type="number" stroke="#64748B" tickFormatter={(v) => `${v}%`} />
                <YAxis type="category" dataKey="team" stroke="#475569" width={52} />
                <Tooltip
                  contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#17212F", boxShadow: "0 4px 12px rgba(23,33,47,0.08)", borderRadius: 12 }}
                  formatter={(value: number) => [`${value}%`, "Title Prob"]}
                />
                <Bar dataKey="champPct" radius={[0, 6, 6, 0]}>
                  {champChart.map((entry, idx) => (
                    <Cell key={entry.team} fill={idx === 0 ? "#0F766E" : idx < 3 ? "#2563EB" : "#94A3B8"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation
            text="Estimated share of simulated tournaments won by each team. Based on 50,000 random seasons using historical Elo strength — not a guarantee."
            source="Phase 4 Monte Carlo Engine"
          />
        </div>

        <div className="rounded-2xl p-5 pastel-pink">
          <h2 className="text-base font-semibold text-[#1E293B]">Playoff & Final Appearance Probabilities (%)</h2>
          <p className="mb-4 text-xs text-[#64748B]">Simulated top-4 qualification and final appearances (n = {data.latest_simulation.n_simulations.toLocaleString()})</p>
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={champChart} margin={{ bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis dataKey="team" stroke="#475569" />
                <YAxis stroke="#64748B" tickFormatter={(v) => `${v}%`} />
                <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#17212F", boxShadow: "0 4px 12px rgba(23,33,47,0.08)", borderRadius: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11, color: "#475569" }} />
                <Bar dataKey="playoffPct" name="Playoff %" fill="#0F766E" radius={[4, 4, 0, 0]} />
                <Bar dataKey="finalPct" name="Final %" fill="#D97706" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation
            text="Green bars show top-4 playoff qualification odds; amber bars show final appearance odds across 50,000 simulated tournaments."
            source="Phase 4 Monte Carlo Engine"
          />
        </div>
      </div>

      <MethodologyPanel title="How to read these simulated tournament estimates">
        <p>
          Each simulated season plays out an illustrative 70-match league stage and 4-match IPL playoff bracket
          using the validated Phase 3 Elo baseline. A 50/50 coin-flip model scores <strong>0.6931</strong> Log Loss;
          values close to 0.693 reflect the high unpredictability of pre-match T20 cricket.
        </p>
      </MethodologyPanel>

      <div className="panel">
        <h2 className="text-base font-semibold text-[#17212F] mb-3">Simulated Standings Summary (Scenario A)</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-[#64748B] border-b border-[#E3E8EF]">
              <tr>
                <th className="py-2 pr-4">Team</th>
                <th className="py-2 px-3 text-right">Regressed Elo</th>
                <th className="py-2 px-3 text-right">Champ %</th>
                <th className="py-2 px-3 text-right">95% MC Sampling CI</th>
                <th className="py-2 px-3 text-right">Playoff %</th>
                <th className="py-2 px-3 text-right">Final %</th>
                <th className="py-2 pl-3 text-right">Avg Pts</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E8EDF2]">
              {results.map((r) => (
                <tr key={r.team} className="hover:bg-[#F3F5F7]">
                  <td className="py-2.5 pr-4 font-semibold text-[#17212F]">{r.team}</td>
                  <td className="py-2.5 px-3 text-right text-[#475569]">{r.elo_input.toFixed(1)}</td>
                  <td className="py-2.5 px-3 text-right font-semibold text-[#0F766E]">{(r.champ_prob * 100).toFixed(2)}%</td>
                  <td className="py-2.5 px-3 text-right text-xs text-[#64748B]">
                    [{(r.champ_ci95_low * 100).toFixed(2)}–{(r.champ_ci95_high * 100).toFixed(2)}%]
                  </td>
                  <td className="py-2.5 px-3 text-right text-[#15803D]">{(r.playoff_prob * 100).toFixed(1)}%</td>
                  <td className="py-2.5 px-3 text-right text-[#B45309]">{(r.final_prob * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pl-3 text-right text-[#475569]">{r.avg_points.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="panel">
        <h3 className="text-sm font-semibold text-[#17212F] mb-2">Known Modeling Limitations</h3>
        <ul className="list-disc pl-5 space-y-1 text-xs text-[#64748B]">
          {data.limitations.map((lim) => (
            <li key={lim}>{lim}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
