import { useEffect, useState } from "react";
import { Microscope, SlidersHorizontal } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartExplanation, LimitationNotice, MethodologyPanel } from "../components/ExplanationSystem";
import { ErrorView, LoadingView } from "../components/StateViews";

export default function ExplainabilityPage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [stateCfg, setStateCfg] = useState({ runs: 120, target: 180, wickets_remaining: 6, balls_remaining: 36 });
  const [liveExp, setLiveExp] = useState<any>(null);
  const [sens, setSens] = useState<any>(null);

  useEffect(() => {
    fetch("/api/v1/explainability/summary")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((d) => {
        setData(d);
        setLiveExp(d.sample_in_match_explanation);
        setSens(d.sample_sensitivity);
      })
      .catch((e: Error) => setError(e.message));
  }, []);

  const runLiveExplain = async () => {
    const q = new URLSearchParams({
      innings_number: "2",
      runs: String(stateCfg.runs),
      target: String(stateCfg.target),
      wickets_remaining: String(stateCfg.wickets_remaining),
      balls_remaining: String(stateCfg.balls_remaining),
    });
    const [expRes, sensRes] = await Promise.all([
      fetch(`/api/v1/explainability/live-state?${q}`).then((r) => r.json()),
      fetch(`/api/v1/explainability/sensitivity?${q}`).then((r) => r.json()),
    ]);
    setLiveExp(expRes);
    setSens(sensRes);
  };

  if (error) return <ErrorView message={error} />;
  if (!data) return <LoadingView label="Loading explainability diagnostics..." />;

  const permData = (data.global_permutation_importance_2022_2025 ?? []).slice(0, 8);
  const contribData = liveExp?.contributions ?? [];

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-2xl p-5 pastel-blue space-y-1.5">
          <div className="kpi-label">Phase 20 Pre-Match Baseline (1 Feature)</div>
          <div className="text-sm font-semibold text-[#1E293B]">Exact Logistic Transformation (No Fake SHAP)</div>
          <p className="text-xs text-[#475569]">
            <code>{data.sample_damped_elo_explanation.equation}</code>
          </p>
          <p className="text-xs text-[#475569]">
            Example (+65 Elo diff → logit {data.sample_damped_elo_explanation.logit} →{" "}
            <strong>{(data.sample_damped_elo_explanation.predicted_prob_team1 * 100).toFixed(1)}%</strong>).
          </p>
        </div>
        <div className="rounded-2xl p-5 pastel-mint space-y-1.5">
          <div className="kpi-label">Phase 10 In-Match Model (10 Features)</div>
          <div className="text-sm font-semibold text-[#1E293B]">Exact Additive Log-Odds Attribution</div>
          <p className="text-xs text-[#475569]">
            Reconstruction abs error:{" "}
            <strong>{liveExp?.reconstruction_abs_error ?? 0}</strong> (exact to floating-point precision).
          </p>
          <p className="text-xs text-[#475569]">
            Estimated batting win prob: <strong>{((liveExp?.model_direct_prob ?? 0.5) * 100).toFixed(1)}%</strong>
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-2xl p-5 pastel-lavender">
          <h3 className="text-sm font-semibold text-[#1E293B] mb-2 flex items-center gap-1.5">
            <Microscope className="h-4 w-4 text-[#7C3AED]" aria-hidden="true" />
            Held-Out Permutation Importance (2022–2025 Log Loss Rise)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={permData} layout="vertical" margin={{ left: 24, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis type="number" stroke="#64748B" />
                <YAxis type="category" dataKey="feature" width={130} tick={{ fill: "#475569", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#1E293B" }} />
                <Bar dataKey="mean_log_loss_increase" name="Log Loss Increase" fill="#7C3AED" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation text="Larger bars mean shuffling that feature hurts out-of-sample 2022–2025 accuracy more. Correlated features share importance." />
        </div>

        <div className="rounded-2xl p-5 pastel-cyan">
          <h3 className="text-sm font-semibold text-[#1E293B] mb-2">
            Additive Log-Odds Contributions (Current Match State)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={contribData} layout="vertical" margin={{ left: 24, right: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis type="number" stroke="#64748B" />
                <YAxis type="category" dataKey="feature" width={130} tick={{ fill: "#475569", fontSize: 10 }} />
                <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#1E293B" }} />
                <ReferenceLine x={0} stroke="#64748B" />
                <Bar dataKey="log_odds_contribution" name="Log-Odds Contribution">
                  {contribData.map((c: any) => (
                    <Cell key={c.feature} fill={c.log_odds_contribution >= 0 ? "#0F766E" : "#DC6B4A"} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation text="Teal pushes win probability up for the batting team; coral pushes it down. All bars plus intercept reconstruct the exact logit." />
        </div>
      </div>

      <div className="rounded-2xl p-5 pastel-peach space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-[#1E293B] flex items-center gap-1.5">
            <SlidersHorizontal className="h-4 w-4 text-[#D97706]" aria-hidden="true" />
            Counterfactual Sensitivity Explorer (2nd Innings Chase)
          </h3>
          <button
            type="button"
            onClick={runLiveExplain}
            className="rounded-xl bg-[#0F766E] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#115E59]"
          >
            Update Explanation
          </button>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
          <label className="space-y-1">
            <span className="text-[#475569]">Runs Scored</span>
            <input
              type="number"
              value={stateCfg.runs}
              onChange={(e) => setStateCfg({ ...stateCfg, runs: Number(e.target.value) })}
              className="w-full rounded-lg border border-[#CBD5E1] px-2.5 py-1.5"
            />
          </label>
          <label className="space-y-1">
            <span className="text-[#475569]">Target</span>
            <input
              type="number"
              value={stateCfg.target}
              onChange={(e) => setStateCfg({ ...stateCfg, target: Number(e.target.value) })}
              className="w-full rounded-lg border border-[#CBD5E1] px-2.5 py-1.5"
            />
          </label>
          <label className="space-y-1">
            <span className="text-[#475569]">Wickets Left</span>
            <input
              type="number"
              min={0}
              max={10}
              value={stateCfg.wickets_remaining}
              onChange={(e) => setStateCfg({ ...stateCfg, wickets_remaining: Number(e.target.value) })}
              className="w-full rounded-lg border border-[#CBD5E1] px-2.5 py-1.5"
            />
          </label>
          <label className="space-y-1">
            <span className="text-[#475569]">Balls Left</span>
            <input
              type="number"
              min={0}
              max={120}
              value={stateCfg.balls_remaining}
              onChange={(e) => setStateCfg({ ...stateCfg, balls_remaining: Number(e.target.value) })}
              className="w-full rounded-lg border border-[#CBD5E1] px-2.5 py-1.5"
            />
          </label>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th className="p-2">Hypothetical Scenario</th>
                <th className="p-2 text-right">Predicted Prob</th>
                <th className="p-2 text-right">Δ vs Base</th>
              </tr>
            </thead>
            <tbody>
              {(sens?.scenarios ?? []).map((s: any) => (
                <tr key={s.scenario}>
                  <td className="p-2 font-medium text-[#1E293B]">{s.scenario}</td>
                  <td className="p-2 text-right">{(s.predicted_prob * 100).toFixed(1)}%</td>
                  <td className={`p-2 text-right font-semibold ${s.delta_prob >= 0 ? "text-[#15803D]" : "text-[#B91C1C]"}`}>
                    {s.delta_prob >= 0 ? "+" : ""}
                    {(s.delta_prob * 100).toFixed(2)} pp
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <MethodologyPanel title="Correlated Feature Groups & Explanation Limitations">
        <p>
          High-correlation pairs (|r| &gt;= 0.70) detected on 2022–2025 validation states:{" "}
          <strong>{(data.high_correlation_pairs ?? []).length}</strong>. Because correlated features share importance
          under permutation, no feature is automatically removed solely for a low single-feature score.
        </p>
      </MethodologyPanel>

      <LimitationNotice>
        Feature attributions and counterfactual sensitivities explain statistical model behavior — they do not prove
        real-world causal effects in cricket matches.
      </LimitationNotice>
    </div>
  );
}
