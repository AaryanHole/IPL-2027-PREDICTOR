import { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, ShieldCheck, TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ChartExplanation, LimitationNotice, MethodologyPanel } from "../components/ExplanationSystem";
import { ErrorView, LoadingView } from "../components/StateViews";

export default function DriftIntelligencePage() {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/v1/drift/summary")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorView message={error} />;
  if (!data) return <LoadingView label="Loading model drift intelligence..." />;

  const healthy = data.model_health === "healthy_stable";
  const psiRows = Object.entries(data.feature_drift_psi ?? {}).map(([feature, v]: [string, any]) => ({
    feature,
    recent: v.psi_2018_21_vs_2022_25,
    holdout: v.psi_2022_25_vs_2026,
    severity: v.severity,
  }));

  const timeline = data.season_stability_timeline ?? [];
  const compRows = Object.entries(data.comparison ?? {}).map(([name, m]: [string, any]) => ({
    name,
    oof_ll: m.oof_2022_2025.log_loss,
    oof_brier: m.oof_2022_2025.brier_score,
    oof_auc: m.oof_2022_2025.roc_auc,
    ho_ll: m.holdout_2026.log_loss,
  }));

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl p-5 pastel-mint">
          <div className="flex items-center justify-between">
            <span className="kpi-label">Model Health</span>
            {healthy ? (
              <CheckCircle2 className="h-4 w-4 text-[#15803D]" aria-hidden="true" />
            ) : (
              <AlertTriangle className="h-4 w-4 text-[#B45309]" aria-hidden="true" />
            )}
          </div>
          <div className="kpi-value text-lg mt-2">{healthy ? "Stable" : "Review Alert"}</div>
          <p className="mt-1 text-xs text-[#475569]">
            Page-Hinkley alerts: {data.page_hinkley_error_drift.alert_count} (max {data.page_hinkley_error_drift.max_ph_stat})
          </p>
        </div>

        <div className="rounded-2xl p-5 pastel-blue">
          <div className="flex items-center justify-between">
            <span className="kpi-label">Active Protected Model</span>
            <ShieldCheck className="h-4 w-4 text-[#2563EB]" aria-hidden="true" />
          </div>
          <div className="kpi-value text-sm break-all mt-2 leading-snug">{data.active_model_after_governance}</div>
          <p className="mt-1 text-xs text-[#475569]">Decision: {data.adaptation_decision.action}</p>
        </div>

        <div className="rounded-2xl p-5 pastel-lavender">
          <div className="flex items-center justify-between">
            <span className="kpi-label">Phase 20 Baseline OOF LL</span>
            <TrendingUp className="h-4 w-4 text-[#7C3AED]" aria-hidden="true" />
          </div>
          <div className="kpi-value">{data.comparison.phase20_damped_elo.oof_2022_2025.log_loss.toFixed(5)}</div>
          <p className="mt-1 text-xs text-[#475569]">Lower is better (2022–2025, n=288)</p>
        </div>

        <div className="rounded-2xl p-5 pastel-peach">
          <div className="flex items-center justify-between">
            <span className="kpi-label">Adaptive-K Elo OOF LL</span>
            <TrendingUp className="h-4 w-4 text-[#D97706]" aria-hidden="true" />
          </div>
          <div className="kpi-value">{data.comparison.adaptive_k_elo.oof_2022_2025.log_loss.toFixed(5)}</div>
          <p className="mt-1 text-xs text-[#475569]">
            Sig vs baseline: {data.paired_adaptive_vs_damped_oof.statistically_significant_95 ? "Yes" : "No"}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-2xl p-5 pastel-cyan">
          <h3 className="text-sm font-semibold text-[#1E293B] mb-2">
            Season Stability Timeline (Log Loss, Lower is Better)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={timeline}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis dataKey="season" stroke="#475569" />
                <YAxis domain={[0.66, 0.74]} stroke="#64748B" />
                <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#1E293B" }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={0.6931} stroke="#DC6B4A" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="damped_p20_ll" name="Phase 20 Damped Elo" stroke="#0F766E" strokeWidth={2} />
                <Line type="monotone" dataKey="adaptive_k_ll" name="Adaptive-K Elo" stroke="#2563EB" strokeWidth={2} />
                <Line type="monotone" dataKey="fixed_k20_ll" name="Fixed K=20 Raw" stroke="#D97706" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation text="Dashed coral line shows 0.6931 coin-flip Log Loss. The 2026 season remained strictly locked during evaluation." />
        </div>

        <div className="rounded-2xl p-5 pastel-pink">
          <h3 className="text-sm font-semibold text-[#1E293B] mb-2">
            Feature Distribution Shift (PSI — Higher = Larger Shift)
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={psiRows}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis dataKey="feature" tick={{ fill: "#475569", fontSize: 10 }} />
                <YAxis stroke="#64748B" />
                <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#1E293B" }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={0.10} stroke="#D97706" strokeDasharray="3 3" />
                <ReferenceLine y={0.20} stroke="#B91C1C" strokeDasharray="3 3" />
                <Bar dataKey="recent" name="2018–21 vs 2022–25" fill="#7C3AED" radius={[4, 4, 0, 0]} />
                <Bar dataKey="holdout" name="2022–25 vs 2026" fill="#0F766E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation text="PSI < 0.10 = stable, 0.10–0.20 = moderate shift, >= 0.20 = major shift. Distribution shift does not automatically mean concept drift." />
        </div>
      </div>

      <div className="rounded-2xl p-5 pastel-blue overflow-x-auto">
        <h3 className="text-sm font-semibold text-[#1E293B] mb-3">Adaptive vs Baseline Elo Comparison</h3>
        <table className="data-table">
          <thead>
            <tr>
              <th className="p-2.5">Model / Configuration</th>
              <th className="p-2.5 text-right">OOF 2022–25 Log Loss</th>
              <th className="p-2.5 text-right">OOF Brier</th>
              <th className="p-2.5 text-right">OOF AUC</th>
              <th className="p-2.5 text-right">Locked 2026 Log Loss</th>
            </tr>
          </thead>
          <tbody>
            {compRows.map((r) => (
              <tr key={r.name}>
                <td className="p-2.5 font-medium text-[#1E293B]">{r.name}</td>
                <td className="p-2.5 text-right text-[#0F766E] font-semibold">{r.oof_ll.toFixed(5)}</td>
                <td className="p-2.5 text-right">{r.oof_brier.toFixed(5)}</td>
                <td className="p-2.5 text-right">{r.oof_auc.toFixed(4)}</td>
                <td className="p-2.5 text-right">{r.ho_ll.toFixed(5)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <MethodologyPanel title="How Safe Model Adaptation Governance Works">
        <p>
          <strong>Decision recorded:</strong> {data.adaptation_decision.action} — {data.adaptation_decision.reason}
        </p>
        <p>
          Drift alerts never automatically overwrite the protected Phase 20 baseline. Replacement requires at least
          100 evaluated matches, a paired 95% confidence interval excluding zero, and a minimum Log Loss gain of 0.003.
        </p>
      </MethodologyPanel>

      <LimitationNotice>
        High-scoring IPL venue eras can trigger moderate PSI shifts without necessarily changing the relationship
        between team Elo strength and match winner probability.
      </LimitationNotice>
    </div>
  );
}
