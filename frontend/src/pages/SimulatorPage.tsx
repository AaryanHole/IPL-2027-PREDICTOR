import { useState } from "react";
import { Play } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import type { SimulationJobResponse, SimulationResultsResponse } from "../types/api";
import { ErrorView, LoadingView } from "../components/StateViews";

const SCENARIOS = [
  { id: "A_elo_baseline", label: "A. Historical Elo Baseline (α=0.25)" },
  { id: "B_rating_uncertainty", label: "B. Rating Uncertainty (σ=50 Elo)" },
  { id: "C_higher_variance", label: "C. Higher Match Variance (scale=0.60)" },
  { id: "D_neutral_equal", label: "D. Neutral Equal-Strength (all=1500)" },
  { id: "E_no_regression", label: "E. Full Carry-Over Elo (α=0.00)" },
  { id: "F_standard_logistic_elo", label: "F. Standard Logistic Elo (scale=400)" },
];

export default function SimulatorPage() {
  const [nSim, setNSim] = useState(10000);
  const [seed, setSeed] = useState(42);
  const [scenario, setScenario] = useState("A_elo_baseline");
  const [job, setJob] = useState<SimulationJobResponse | null>(null);
  const [results, setResults] = useState<SimulationResultsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleRun = async () => {
    setError(null);
    setResults(null);
    try {
      const submitted = await api.runSimulation({
        n_simulations: nSim,
        seed,
        scenario_id: scenario,
        no_result_prob: 0.0072,
      });
      setJob(submitted);

      let current = submitted;
      for (let i = 0; i < 60; i++) {
        await new Promise((r) => setTimeout(r, 250));
        current = await api.getSimulationJob(submitted.job_id);
        setJob(current);
        if (current.status === "completed") {
          const out = await api.getSimulationResults(submitted.job_id);
          setResults(out);
          return;
        }
        if (current.status === "failed") {
          setError(current.error || "Simulation failed");
          return;
        }
      }
    } catch (e) {
      setError((e as Error).message);
    }
  };

  return (
    <div className="space-y-6">
      <div className="panel space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-[#17212F]">Interactive Monte Carlo Simulator</h2>
          <p className="text-xs text-[#64748B]">Runs asynchronously on the FastAPI backend using the verified Phase 4 vectorized NumPy engine (illustrative 70-match schedule).</p>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-4 items-end">
          <div>
            <label className="kpi-label block mb-1" htmlFor="sim-scenario">Scenario</label>
            <select
              id="sim-scenario"
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
              className="w-full rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#17212F]"
            >
              {SCENARIOS.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
            </select>
          </div>
          <div>
            <label className="kpi-label block mb-1" htmlFor="sim-count">Simulations</label>
            <select
              id="sim-count"
              value={nSim}
              onChange={(e) => setNSim(parseInt(e.target.value, 10))}
              className="w-full rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#17212F]"
            >
              <option value={5000}>5,000</option>
              <option value={10000}>10,000</option>
              <option value={25000}>25,000</option>
              <option value={50000}>50,000</option>
            </select>
          </div>
          <div>
            <label className="kpi-label block mb-1" htmlFor="sim-seed">Random Seed</label>
            <input
              id="sim-seed"
              type="number"
              value={seed}
              onChange={(e) => setSeed(parseInt(e.target.value || "0", 10))}
              className="w-full rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#17212F]"
            />
          </div>
          <button
            type="button"
            disabled={job?.status === "queued" || job?.status === "running"}
            onClick={() => void handleRun()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-sm font-semibold text-navy-950 hover:bg-emerald-400 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            Run Simulation
          </button>
        </div>

        {job && (
          <div className="text-xs text-[#64748B]">
            Job <code className="text-[#0F766E]">{job.job_id}</code> · Status:{" "}
            <strong className={job.status === "completed" ? "text-[#15803D]" : "text-[#B45309]"}>{job.status}</strong>
          </div>
        )}
      </div>

      {error && <ErrorView message={error} />}
      {job && (job.status === "queued" || job.status === "running") && <LoadingView label={`Running ${nSim.toLocaleString()} simulated IPL seasons...`} />}

      {results && (
        <div className="panel space-y-5">
          <div className="flex flex-wrap justify-between gap-2">
            <h3 className="text-base font-semibold text-[#17212F]">Simulation Results ({results.n_simulations.toLocaleString()} runs)</h3>
            <span className="text-xs text-[#64748B]">Σ P(Champion) = {results.champ_prob_sum.toFixed(4)}</span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={results.team_results.map((r) => ({ team: r.team, champPct: +(r.champ_prob * 100).toFixed(2) }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis dataKey="team" stroke="#475569" />
                <YAxis stroke="#64748B" tickFormatter={(v) => `${v}%`} />
                <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#17212F", boxShadow: "0 4px 12px rgba(23,33,47,0.08)", borderRadius: 12 }} />
                <Bar dataKey="champPct" name="Champ %" fill="#0F766E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <table className="w-full text-sm">
            <thead className="text-xs uppercase text-[#64748B] border-b border-[#E3E8EF]">
              <tr>
                <th className="py-2 text-left">Team</th>
                <th className="py-2 text-right">Champ %</th>
                <th className="py-2 text-right">Playoff %</th>
                <th className="py-2 text-right">Final %</th>
                <th className="py-2 text-right">Avg Pts</th>
                <th className="py-2 text-right">Avg Pos</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E8EDF2]">
              {results.team_results.map((r) => (
                <tr key={r.team}>
                  <td className="py-2 font-semibold text-[#17212F]">{r.team}</td>
                  <td className="py-2 text-right text-[#0F766E]">{(r.champ_prob * 100).toFixed(2)}%</td>
                  <td className="py-2 text-right text-[#15803D]">{(r.playoff_prob * 100).toFixed(1)}%</td>
                  <td className="py-2 text-right text-[#B45309]">{(r.final_prob * 100).toFixed(1)}%</td>
                  <td className="py-2 text-right text-[#475569]">{r.avg_points.toFixed(2)}</td>
                  <td className="py-2 text-right text-[#64748B]">{r.avg_position.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
