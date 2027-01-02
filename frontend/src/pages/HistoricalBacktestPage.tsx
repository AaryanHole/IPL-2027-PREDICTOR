import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";
import { ChartExplanation, MetricInfoTooltip } from "../components/ExplanationSystem";

interface SeasonRow {
  season_year: number;
  actual_champion: string;
  mc_champion_prob: number;
  mc_champion_rank: number;
  mc_predicted_top_team: string;
  mc_playoff_top4_overlap: number;
  mc_pos_mae: number;
  equal_prob: number;
}

export default function HistoricalBacktestPage() {
  const [summary, setSummary] = useState<Record<string, unknown> | null>(null);
  const [seasons, setSeasons] = useState<SeasonRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getHistoricalSummary(), api.getHistoricalSeasons()])
      .then(([sum, sea]) => {
        setSummary(sum);
        setSeasons(sea.seasons as unknown as SeasonRow[]);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorView message={error} />;
  if (!summary) return <LoadingView label="Loading Phase 5 historical backtest..." />;

  const pt = summary.points_table_reconstruction_summary as { exact_top4_seasons: number; total_seasons: number; total_playoff_team_matches: number; total_possible_playoff_slots: number };
  const wf = summary.walk_forward_aggregate as { n_matches: number; log_loss: number; brier_score: number; roc_auc: number; accuracy: number };
  const bc = summary.baseline_comparison as Record<string, { mean_champ_prob: number; mean_champ_rank: number; top1_hit_rate: number; top3_coverage: number; mean_log_score: number; mean_playoff_overlap_out_of_4: number }>;

  const chartData = seasons.map((s) => ({
    season: s.season_year,
    champProb: +(s.mc_champion_prob * 100).toFixed(2),
    equalProb: +(s.equal_prob * 100).toFixed(2),
  }));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl p-5 pastel-blue">
          <div className="kpi-label">Points-Table Validation</div>
          <div className="kpi-value">{pt.exact_top4_seasons}/{pt.total_seasons}</div>
          <div className="text-xs text-[#475569]">{pt.total_playoff_team_matches}/{pt.total_possible_playoff_slots} playoff teams matched</div>
        </div>
        <div className="rounded-2xl p-5 pastel-lavender">
          <div className="kpi-label inline-flex items-center">
            Walk-Forward AUC <MetricInfoTooltip metricKey="roc_auc" />
          </div>
          <div className="kpi-value">{wf.roc_auc.toFixed(4)}</div>
          <div className="text-xs text-[#475569]">Higher is better · n = {wf.n_matches} matches</div>
        </div>
        <div className="rounded-2xl p-5 pastel-mint">
          <div className="kpi-label inline-flex items-center">
            Walk-Forward Log Loss <MetricInfoTooltip metricKey="log_loss" />
          </div>
          <div className="kpi-value">{wf.log_loss.toFixed(5)}</div>
          <div className="text-xs text-[#475569]">Brier {wf.brier_score.toFixed(5)} · Acc {(wf.accuracy * 100).toFixed(2)}%</div>
        </div>
        <div className="rounded-2xl p-5 pastel-peach">
          <div className="kpi-label">Top-3 Champion Coverage</div>
          <div className="kpi-value">{(bc.phase4_monte_carlo.top3_coverage * 100).toFixed(1)}%</div>
          <div className="text-xs text-[#475569]">Top-1: {(bc.phase4_monte_carlo.top1_hit_rate * 100).toFixed(1)}% (3/17 seasons)</div>
        </div>
      </div>

      <div className="panel">
        <h2 className="text-base font-semibold text-[#17212F] mb-1">Pre-Season P(Actual Champion) vs Equal Baseline (2010–2026)</h2>
        <p className="text-xs text-[#64748B] mb-4">Includes unsuccessful mega-auction / regime-shift seasons (2022–2025) transparently.</p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
              <XAxis dataKey="season" stroke="#475569" />
              <YAxis stroke="#64748B" tickFormatter={(v) => `${v}%`} />
              <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#17212F", boxShadow: "0 4px 12px rgba(23,33,47,0.08)", borderRadius: 12 }} />
              <ReferenceLine y={10} stroke="#DC6B4A" strokeDasharray="4 4" />
              <Bar dataKey="champProb" name="MC P(Actual Champ) %" fill="#0F766E" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <ChartExplanation
          text="Blue bars show the probability our pre-season model gave the eventual champion before each season started. The dashed red line marks a 10% equal-chance reference."
          source="Phase 5 Pre-Season Backtest (2010–2026)"
        />
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-[#17212F] mb-3">Baseline Comparison (17 Seasons, Identical Schedules)</h3>
        <table className="w-full text-sm">
          <thead className="text-xs uppercase text-[#64748B] border-b border-[#E3E8EF]">
            <tr>
              <th className="py-2 text-left">Method</th>
              <th className="py-2 text-right">Mean P(Champ)</th>
              <th className="py-2 text-right">Mean Rank</th>
              <th className="py-2 text-right">Top-1 Hit</th>
              <th className="py-2 text-right">Top-3 Cov</th>
              <th className="py-2 text-right">Log Score</th>
              <th className="py-2 text-right">PO Overlap (/4)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E8EDF2]">
            {Object.entries(bc).map(([name, m]) => (
              <tr key={name}>
                <td className="py-2 font-medium text-[#17212F]">{name}</td>
                <td className="py-2 text-right text-[#0F766E]">{(m.mean_champ_prob * 100).toFixed(2)}%</td>
                <td className="py-2 text-right text-[#475569]">{m.mean_champ_rank.toFixed(2)}</td>
                <td className="py-2 text-right text-[#475569]">{(m.top1_hit_rate * 100).toFixed(1)}%</td>
                <td className="py-2 text-right text-[#15803D]">{(m.top3_coverage * 100).toFixed(1)}%</td>
                <td className="py-2 text-right text-[#475569]">{m.mean_log_score.toFixed(4)}</td>
                <td className="py-2 text-right text-[#B45309]">{m.mean_playoff_overlap_out_of_4.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
