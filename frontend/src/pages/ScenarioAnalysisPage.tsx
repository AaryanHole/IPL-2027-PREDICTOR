import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import type { ScenariosResponse } from "../types/api";
import { ErrorView, LoadingView } from "../components/StateViews";

export default function ScenarioAnalysisPage() {
  const [data, setData] = useState<ScenariosResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getScenarios().then(setData).catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorView message={error} />;
  if (!data) return <LoadingView label="Loading sensitivity scenarios..." />;

  const chartData = data.cross_scenario_summary.map((r) => ({
    team: r.team,
    "A: Base": +(r.probs_by_scenario.A_elo_baseline * 100).toFixed(2),
    "B: Noise=50": +(r.probs_by_scenario.B_rating_uncertainty * 100).toFixed(2),
    "C: Var=0.6": +(r.probs_by_scenario.C_higher_variance * 100).toFixed(2),
    "D: Neutral": +(r.probs_by_scenario.D_neutral_equal * 100).toFixed(2),
    "E: NoReg": +(r.probs_by_scenario.E_no_regression * 100).toFixed(2),
    "F: StdLog": +(r.probs_by_scenario.F_standard_logistic_elo * 100).toFixed(2),
  }));

  return (
    <div className="space-y-6">
      <div className="panel">
        <h2 className="text-lg font-semibold text-[#17212F]">Scenario & Sensitivity Analysis (A–F)</h2>
        <p className="mb-4 text-xs text-[#64748B]">
          Compares Phase 4 championship probabilities across model, noise, variance, and regression assumptions. Spread reflects real-world model uncertainty, not sampling error.
        </p>
        <div className="h-96">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
              <XAxis dataKey="team" stroke="#475569" />
              <YAxis stroke="#64748B" tickFormatter={(v) => `${v}%`} />
              <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#17212F", boxShadow: "0 4px 12px rgba(23,33,47,0.08)", borderRadius: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="A: Base" fill="#0F766E" />
              <Bar dataKey="B: Noise=50" fill="#2563EB" />
              <Bar dataKey="C: Var=0.6" fill="#0F766E" />
              <Bar dataKey="D: Neutral" fill="#64748b" />
              <Bar dataKey="E: NoReg" fill="#D97706" />
              <Bar dataKey="F: StdLog" fill="#ef4444" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {Object.entries(data.scenarios).map(([sid, sc]) => (
          <div key={sid} className="panel">
            <h3 className="text-sm font-semibold text-[#0F766E]">{sc.label}</h3>
            <p className="mt-1 text-xs text-[#64748B]">{sc.description}</p>
            <p className="mt-2 text-[11px] text-slate-500">Simulations: {sc.n_simulations.toLocaleString()}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
