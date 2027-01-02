import { useEffect, useState } from "react";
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
import { Scale, ShieldCheck, TrendingUp } from "lucide-react";
import {
  ChartExplanation,
  LimitationNotice,
  MethodologyPanel,
} from "../components/ExplanationSystem";
import { ErrorView, LoadingView } from "../components/StateViews";

interface MetricsBlock {
  n_matches: number;
  log_loss: number;
  brier_score: number;
  roc_auc: number;
  accuracy: number;
  ece: number;
  ece_quantile: number;
  mce_quantile: number;
  mean_abs_edge: number;
  calibration_intercept: number;
  calibration_slope: number;
  reliability: number;
  resolution: number;
  uncertainty: number;
}

interface PairedTest {
  delta_log_loss_b_minus_a: number;
  delta_log_loss_ci95: [number, number];
  statistically_significant_95: boolean;
}

interface MethodEntry {
  method: string;
  oof_2022_2025: MetricsBlock;
  locked_holdout_2026: MetricsBlock;
  paired_vs_baseline?: PairedTest;
}

interface ReliabilityBin {
  bin: string;
  count: number;
  mean_predicted: number;
  observed_rate: number;
  abs_gap: number;
  signed_gap: number;
  ci95_low: number;
  ci95_high: number;
}

interface SeasonEntry extends MetricsBlock {
  season: number;
  is_holdout: boolean;
  mean_predicted: number;
  observed_rate: number;
  bias: number;
}

interface RollingPoint {
  match_end_idx: number;
  season_end: number;
  rolling_ece: number;
  rolling_brier: number;
  abs_bias: number;
}

interface AuditEntry {
  candidate: string;
  decision: string;
  delta_log_loss: number;
  ece_delta: number;
  significant_95: boolean;
  reason: string;
}

interface SummaryPayload {
  baseline_model: string;
  extended_oof_total: number;
  oof_n_matches: number;
  holdout_n_matches: number;
  calibration_train_counts: Record<string, number>;
  learned_temperatures: Record<string, number>;
  drift_summary: string;
  limitations: string[];
  governance: {
    decision: string;
    selected_method: string;
    rationale: string;
    audit_log: AuditEntry[];
  };
}

const METHOD_LABELS: Record<string, string> = {
  uncalibrated_baseline: "Uncalibrated Elo",
  temperature_scaling: "Temperature Scaling",
  platt_scaling: "Platt Scaling",
  beta_calibration: "Beta Calibration",
  isotonic_regression: "Isotonic Regression",
};

export default function CalibrationIntelligencePage() {
  const [summary, setSummary] = useState<SummaryPayload | null>(null);
  const [methods, setMethods] = useState<MethodEntry[]>([]);
  const [selectedMethod, setSelectedMethod] = useState("uncalibrated_baseline");
  const [bins, setBins] = useState<ReliabilityBin[]>([]);
  const [seasons, setSeasons] = useState<SeasonEntry[]>([]);
  const [rolling, setRolling] = useState<RollingPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    Promise.all([
      fetch("/api/v1/calibration/summary").then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      }),
      fetch("/api/v1/calibration/methods").then((r) => r.json()),
      fetch("/api/v1/calibration/seasons").then((r) => r.json()),
      fetch("/api/v1/calibration/rolling").then((r) => r.json()),
    ])
      .then(([s, m, se, ro]) => {
        if (!alive) return;
        setSummary(s);
        setMethods(m.methods ?? []);
        setSeasons(se.seasons ?? []);
        setRolling(ro.rolling ?? []);
      })
      .catch((e) => alive && setError(String(e)))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    let alive = true;
    fetch(`/api/v1/calibration/reliability?method=${encodeURIComponent(selectedMethod)}`)
      .then((r) => r.json())
      .then((d) => alive && setBins(d.bins ?? []))
      .catch(() => alive && setBins([]));
    return () => {
      alive = false;
    };
  }, [selectedMethod]);

  if (loading) return <LoadingView label="Loading calibration intelligence..." />;
  if (error || !summary) return <ErrorView message={error ?? "Missing calibration report"} />;

  const baseEntry = methods.find((m) => m.method === "uncalibrated_baseline");
  const eceChartData = methods.map((m) => ({
    name: METHOD_LABELS[m.method] ?? m.method,
    ece: Number((m.oof_2022_2025.ece * 100).toFixed(2)),
    logLoss: m.oof_2022_2025.log_loss,
  }));

  const reliabilityPlotData = bins.map((b) => ({
    bin: b.bin,
    predicted: Number((b.mean_predicted * 100).toFixed(1)),
    observed: Number((b.observed_rate * 100).toFixed(1)),
    count: b.count,
  }));

  const seasonChartData = seasons.map((s) => ({
    season: String(s.season) + (s.is_holdout ? "*" : ""),
    ece: Number((s.ece * 100).toFixed(2)),
    logLoss: s.log_loss,
    brier: s.brier_score,
  }));

  return (
    <div className="space-y-6">
      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-2xl border border-blue-200/70 p-4 pastel-blue">
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-[#2563EB]">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Governance Decision
          </div>
          <p className="mt-1.5 text-sm font-semibold break-all text-[#1E293B]">
            {summary.governance.decision}
          </p>
          <p className="mt-1 text-xs text-[#475569]">
            Protected baseline: <span className="font-mono">{summary.baseline_model}</span>
          </p>
        </div>

        <div className="rounded-2xl border border-emerald-200/70 p-4 pastel-mint">
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-[#0F766E]">
            <Scale className="h-3.5 w-3.5" aria-hidden="true" />
            Baseline Calibration (2022–2025)
          </div>
          <p className="mt-1.5 text-xl font-bold text-[#1E293B]">
            ECE {baseEntry ? (baseEntry.oof_2022_2025.ece * 100).toFixed(2) : "—"}%
          </p>
          <p className="mt-1 text-xs text-[#475569]">
            n={summary.oof_n_matches} decisive matches · Lower is better · LL{" "}
            {baseEntry?.oof_2022_2025.log_loss.toFixed(5)}
          </p>
        </div>

        <div className="rounded-2xl border border-violet-200/70 p-4 pastel-lavender">
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-[#7C3AED]">
            <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
            Calibration Drift Status
          </div>
          <p className="mt-1.5 text-sm font-semibold text-[#1E293B]">{summary.drift_summary}</p>
          <p className="mt-1 text-xs text-[#475569]">
            Extended history: n={summary.extended_oof_total} · Locked 2026: n=
            {summary.holdout_n_matches}
          </p>
        </div>
      </div>

      {/* Method Comparison Table */}
      <div className="rounded-2xl border border-cyan-200/70 p-5 pastel-cyan">
        <div className="mb-3">
          <h3 className="text-sm font-semibold text-[#1E293B]">
            Walk-Forward Calibration Method Comparison (2022–2025 OOF)
          </h3>
          <p className="text-xs text-[#475569]">
            Every calibrator is fitted strictly on prior seasons (2015 to year−1). Lower Log Loss,
            Brier, and ECE are better.
          </p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-cyan-200/80 text-[11px] uppercase tracking-wider text-[#475569]">
                <th className="py-2 pr-3">Method</th>
                <th className="py-2 px-2 text-right">Log Loss</th>
                <th className="py-2 px-2 text-right">Brier</th>
                <th className="py-2 px-2 text-right">ECE (eq)</th>
                <th className="py-2 px-2 text-right">ECE (q)</th>
                <th className="py-2 px-2 text-right">Slope</th>
                <th className="py-2 px-2 text-right">ΔLL vs Base</th>
                <th className="py-2 pl-2 text-right">95% CI (Sig.)</th>
              </tr>
            </thead>
            <tbody>
              {methods.map((m) => {
                const o = m.oof_2022_2025;
                const pb = m.paired_vs_baseline;
                return (
                  <tr
                    key={m.method}
                    className="border-b border-cyan-100/80 last:border-0 text-[#1E293B]"
                  >
                    <td className="py-2 pr-3 font-medium">
                      {METHOD_LABELS[m.method] ?? m.method}
                    </td>
                    <td className="py-2 px-2 text-right font-mono">{o.log_loss.toFixed(5)}</td>
                    <td className="py-2 px-2 text-right font-mono">{o.brier_score.toFixed(5)}</td>
                    <td className="py-2 px-2 text-right font-mono">{o.ece.toFixed(5)}</td>
                    <td className="py-2 px-2 text-right font-mono">{o.ece_quantile.toFixed(5)}</td>
                    <td className="py-2 px-2 text-right font-mono">
                      {o.calibration_slope.toFixed(2)}
                    </td>
                    <td className="py-2 px-2 text-right font-mono">
                      {pb
                        ? `${pb.delta_log_loss_b_minus_a >= 0 ? "+" : ""}${pb.delta_log_loss_b_minus_a.toFixed(5)}`
                        : "baseline"}
                    </td>
                    <td className="py-2 pl-2 text-right font-mono text-[11px] text-[#475569]">
                      {pb
                        ? `[${pb.delta_log_loss_ci95[0].toFixed(4)}, ${pb.delta_log_loss_ci95[1].toFixed(4)}] (${pb.statistically_significant_95 ? "Yes" : "No"})`
                        : "—"}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Charts Grid: Reliability Diagram & ECE Comparison */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-2xl border border-pink-200/70 p-5 pastel-pink">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-[#1E293B]">
                Reliability Diagram (Quantile Bins, 2022–2025)
              </h3>
              <p className="text-xs text-[#475569]">
                Predicted vs observed win rate across 5 equal-count buckets.
              </p>
            </div>
            <select
              aria-label="Select calibration method"
              value={selectedMethod}
              onChange={(e) => setSelectedMethod(e.target.value)}
              className="rounded-lg border border-pink-200 bg-white/85 px-2.5 py-1 text-xs text-[#1E293B]"
            >
              {Object.entries(METHOD_LABELS).map(([k, label]) => (
                <option key={k} value={k}>
                  {label}
                </option>
              ))}
            </select>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={reliabilityPlotData} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="bin" tick={{ fontSize: 10, fill: "#475569" }} />
                <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip formatter={(val: number) => `${val}%`} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <ReferenceLine y={50} stroke="#64748B" strokeDasharray="4 4" />
                <Bar dataKey="predicted" name="Mean Predicted %" fill="#7C3AED" radius={[4, 4, 0, 0]} />
                <Bar dataKey="observed" name="Observed Win %" fill="#0F766E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation text="Well-calibrated forecasts match observed win rates inside each probability bucket. Wide gaps reflect high T20 outcome noise inside narrow bins (~58 matches each)." />
        </div>

        <div className="rounded-2xl border border-amber-200/70 p-5 pastel-peach">
          <h3 className="text-sm font-semibold text-[#1E293B]">
            Expected Calibration Error (ECE %) by Method
          </h3>
          <p className="mb-3 text-xs text-[#475569]">
            Equal-width 5-bin ECE on 2022–2025 OOF predictions. Lower is better.
          </p>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={eceChartData}
                layout="vertical"
                margin={{ top: 8, right: 20, left: 20, bottom: 8 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis type="number" unit="%" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip formatter={(val: number) => `${val}%`} />
                <Bar dataKey="ece" name="ECE %" fill="#D97706" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <ChartExplanation text="Post-hoc Platt, Beta, and Isotonic scalers raise ECE compared to the already-damped Elo baseline (0.27%). Temperature scaling keeps ECE low (0.33%) while preserving symmetry." />
        </div>
      </div>

      {/* Season-Wise & Rolling Stability */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="rounded-2xl border border-blue-200/70 p-5 pastel-blue">
          <h3 className="text-sm font-semibold text-[#1E293B]">
            Season-Wise Calibration (Uncalibrated Baseline)
          </h3>
          <p className="mb-3 text-xs text-[#475569]">
            *2026 is the locked final holdout (n={summary.holdout_n_matches}), shown for evaluation
            only.
          </p>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={seasonChartData} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="season" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis unit="%" tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip formatter={(val: number) => `${val}%`} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="ece" name="Season ECE %" fill="#2563EB" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-emerald-200/70 p-5 pastel-mint">
          <h3 className="text-sm font-semibold text-[#1E293B]">
            Rolling 50-Match Calibration Stability (2022–2025)
          </h3>
          <p className="mb-3 text-xs text-[#475569]">
            Sliding window ECE and Brier score across chronological OOF matches.
          </p>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={rolling} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="match_end_idx" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line
                  type="monotone"
                  dataKey="rolling_ece"
                  name="Rolling ECE"
                  stroke="#0F766E"
                  strokeWidth={2}
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey="rolling_brier"
                  name="Rolling Brier"
                  stroke="#7C3AED"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Governance Audit Trail */}
      <MethodologyPanel title="Calibration Governance Audit & Methodology">
        <p className="mb-3 text-xs text-[#475569]">{summary.governance.rationale}</p>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] uppercase tracking-wider text-[#475569]">
                <th className="py-1.5 pr-3">Candidate</th>
                <th className="py-1.5 px-2">Decision</th>
                <th className="py-1.5 px-2 text-right">ΔLL</th>
                <th className="py-1.5 px-2 text-right">ECE Δ</th>
                <th className="py-1.5 pl-2">Reason</th>
              </tr>
            </thead>
            <tbody>
              {summary.governance.audit_log.map((row) => (
                <tr key={row.candidate} className="border-b border-slate-100 last:border-0">
                  <td className="py-1.5 pr-3 font-medium">
                    {METHOD_LABELS[row.candidate] ?? row.candidate}
                  </td>
                  <td className="py-1.5 px-2 font-mono text-[11px] uppercase text-[#B45309]">
                    {row.decision}
                  </td>
                  <td className="py-1.5 px-2 text-right font-mono">
                    {row.delta_log_loss >= 0 ? "+" : ""}
                    {row.delta_log_loss.toFixed(5)}
                  </td>
                  <td className="py-1.5 px-2 text-right font-mono">
                    {row.ece_delta >= 0 ? "+" : ""}
                    {row.ece_delta.toFixed(5)}
                  </td>
                  <td className="py-1.5 pl-2 text-[#475569]">{row.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </MethodologyPanel>

      <LimitationNotice>{summary.limitations.join(" ")}</LimitationNotice>
    </div>
  );
}
