import { useEffect, useState } from "react";
import { Compass, Flame, Handshake, ShieldCheck, Target, Zap } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartExplanation,
  ConfidenceIndicator,
  LimitationNotice,
  MethodologyPanel,
  MetricInfoTooltip,
  SampleSizeIndicator,
} from "../components/ExplanationSystem";

const TEAMS = ["RCB", "CSK", "MI", "KKR", "SRH", "RR", "DC", "PBKS", "GT", "LSG"];
type Tab = "batting" | "bowling" | "matchups" | "partnerships" | "simulator";

export default function StrategyCentrePage() {
  const [tab, setTab] = useState<Tab>("batting");
  const [team, setTeam] = useState<string>("RCB");
  const [battingData, setBattingData] = useState<any>(null);
  const [bowlingData, setBowlingData] = useState<any>(null);
  const [matchups, setMatchups] = useState<any[]>([]);
  const [batterQ, setBatterQ] = useState<string>("");
  const [bowlerQ, setBowlerQ] = useState<string>("");
  const [partnerships, setPartnerships] = useState<any[]>([]);
  const [decisions, setDecisions] = useState<any>(null);
  const [simResult, setSimResult] = useState<any>(null);
  const [simCfg, setSimCfg] = useState({
    runs: 110,
    target: 175,
    wickets_remaining: 6,
    balls_remaining: 42,
    baseline_mean_runs: 16,
    alt_mean_runs: 22,
    alt_wicket_prob: 0.45,
    n_sim: 2000,
    seed: 42,
  });

  useEffect(() => {
    fetch(`/api/v1/strategy/batting/${team}`)
      .then((r) => r.json())
      .then(setBattingData)
      .catch(() => {});
    fetch(`/api/v1/strategy/bowling/${team}`)
      .then((r) => r.json())
      .then(setBowlingData)
      .catch(() => {});
    fetch(`/api/v1/strategy/partnerships?team=${team}&limit=15`)
      .then((r) => r.json())
      .then((d) => setPartnerships(d.partnerships ?? []))
      .catch(() => {});
  }, [team]);

  useEffect(() => {
    const params = new URLSearchParams({ min_balls: "18", limit: "25" });
    if (batterQ) params.set("batter", batterQ);
    if (bowlerQ) params.set("bowler", bowlerQ);
    fetch(`/api/v1/strategy/matchups?${params.toString()}`)
      .then((r) => r.json())
      .then((d) => setMatchups(d.matchups ?? []))
      .catch(() => {});
  }, [batterQ, bowlerQ]);

  useEffect(() => {
    fetch("/api/v1/strategy/decisions")
      .then((r) => r.json())
      .then(setDecisions)
      .catch(() => {});
  }, []);

  const runSimulation = async () => {
    const r = await fetch("/api/v1/strategy/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(simCfg),
    });
    if (r.ok) setSimResult(await r.json());
  };

  const batChart = battingData?.phase_profile
    ? Object.entries(battingData.phase_profile).map(([phase, v]: [string, any]) => ({
        phase,
        sr: v.strike_rate,
        shrunk_sr: v.shrunk_strike_rate,
        dot_pct: v.dot_pct,
      }))
    : [];

  const bowlChart = bowlingData?.phase_profile
    ? Object.entries(bowlingData.phase_profile).map(([phase, v]: [string, any]) => ({
        phase,
        economy: v.economy,
        dot_pct: v.dot_pct,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
            <Compass className="h-6 w-6 text-sky-400" />
            Strategy Centre
          </h2>
          <p className="text-sm text-slate-400 mt-0.5">
            Shrinkage-backed batting/bowling phase strategy, batter-bowler matchups, partnerships, and tactical what-if Monte Carlo.
          </p>
        </div>
        <select
          value={team}
          onChange={(e) => setTeam(e.target.value)}
          className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
        >
          {TEAMS.map((t) => (
            <option key={t} value={t}>
              Franchise: {t}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-wrap gap-2">
        {(
          [
            ["batting", "Batting Strategy", Flame],
            ["bowling", "Bowling Strategy", ShieldCheck],
            ["matchups", "Player Matchups", Target],
            ["partnerships", "Partnerships", Handshake],
            ["simulator", "Tactical Simulator", Zap],
          ] as [Tab, string, typeof Flame][]
        ).map(([key, label, Icon]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition-colors ${
              tab === key
                ? "bg-sky-500/20 text-sky-300 border border-sky-500/40"
                : "bg-slate-900/70 text-slate-400 border border-slate-800 hover:text-slate-100"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {label}
          </button>
        ))}
      </div>

      {tab === "batting" && battingData && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4">
            <h3 className="text-sm font-semibold text-white mb-3">
              {team} Phase Batting Profile (Raw vs Empirical Bayes Shrunk SR)
            </h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={batChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="phase" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} />
                  <Bar dataKey="sr" name="Raw SR" fill="#38bdf8" />
                  <Bar dataKey="shrunk_sr" name="Shrunk SR" fill="#8b5cf6" />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <ChartExplanation
              text="Shrunk Strike Rate blends small-sample batting stats toward a league/position baseline prior so brief cameos do not distort rankings."
              source="Canonical Cricsheet 2008–2026"
            />
          </div>
          <MethodologyPanel title="How empirical Bayes shrinkage & tactical roles work">
            <p>
              Small batting samples (for example, 18 balls faced) can produce inflated strike rates. Each position
              profile blends observed runs with a 60-ball baseline prior. Veterans with 300+ balls are nearly unchanged.
            </p>
          </MethodologyPanel>
          <LimitationNotice>
            Cricsheet delivery logs do not include ball trajectory, swing/seam, pitch wear, or fielding positions.
          </LimitationNotice>
          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="p-3">Batter</th>
                  <th className="p-3">Pos Group</th>
                  <th className="p-3">Role</th>
                  <th className="p-3">Balls</th>
                  <th className="p-3">Raw SR</th>
                  <th className="p-3">
                    Shrunk SR <MetricInfoTooltip metricKey="shrinkage" />
                  </th>
                  <th className="p-3">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {(battingData.batting_order_profiles ?? []).map((r: any) => (
                  <tr key={`${r.player_id}-${r.position_group}`}>
                    <td className="p-3 font-medium text-white">{r.player_name}</td>
                    <td className="p-3 text-slate-400">{r.position_group}</td>
                    <td className="p-3 text-sky-300">{r.tactical_role}</td>
                    <td className="p-3">
                      <SampleSizeIndicator count={r.balls} unit="balls" minReliable={120} />
                    </td>
                    <td className="p-3 text-slate-300">{r.raw_strike_rate}</td>
                    <td className="p-3 font-semibold text-violet-300">{r.shrunk_strike_rate}</td>
                    <td className="p-3">
                      <ConfidenceIndicator level={r.confidence} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "bowling" && bowlingData && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4">
            <h3 className="text-sm font-semibold text-white mb-3">
              {team} Phase Bowling Profile (Economy & Dot %) · Max 4 Overs/Bowler Rule
            </h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bowlChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="phase" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <YAxis tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} />
                  <Bar dataKey="economy" name="Economy" fill="#f59e0b" />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <ChartExplanation
              text="Shrunk Strike Rate blends small-sample batting stats toward a league/position baseline prior so brief cameos do not distort rankings."
              source="Canonical Cricsheet 2008–2026"
            />
          </div>
          <MethodologyPanel title="How empirical Bayes shrinkage & tactical roles work">
            <p>
              Small batting samples (for example, 18 balls faced) can produce inflated strike rates. Each position
              profile blends observed runs with a 60-ball baseline prior. Veterans with 300+ balls are nearly unchanged.
            </p>
          </MethodologyPanel>
          <LimitationNotice>
            Cricsheet delivery logs do not include ball trajectory, swing/seam, pitch wear, or fielding positions.
          </LimitationNotice>
          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="p-3">Bowler</th>
                  <th className="p-3">Best Phase</th>
                  <th className="p-3">Tactical Role</th>
                  <th className="p-3">Balls</th>
                  <th className="p-3">Wkts</th>
                  <th className="p-3">Best Shrunk Econ</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {(bowlingData.bowler_roles ?? []).map((r: any) => (
                  <tr key={r.player_id}>
                    <td className="p-3 font-medium text-white">{r.player_name}</td>
                    <td className="p-3 text-slate-300">{r.best_phase}</td>
                    <td className="p-3 text-emerald-300">{r.tactical_role}</td>
                    <td className="p-3 text-slate-300">{r.total_balls}</td>
                    <td className="p-3 text-white font-semibold">{r.total_wickets}</td>
                    <td className="p-3 text-amber-300">{r.best_shrunk_economy}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "matchups" && (
        <div className="space-y-3">
          <div className="flex flex-wrap gap-3">
            <input
              placeholder="Filter batter..."
              value={batterQ}
              onChange={(e) => setBatterQ(e.target.value)}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
            />
            <input
              placeholder="Filter bowler..."
              value={bowlerQ}
              onChange={(e) => setBowlerQ(e.target.value)}
              className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-white"
            />
          </div>
          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="p-3">Batter</th>
                  <th className="p-3">Bowler</th>
                  <th className="p-3">Balls</th>
                  <th className="p-3">Runs</th>
                  <th className="p-3">Outs</th>
                  <th className="p-3">Shrunk SR</th>
                  <th className="p-3">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {matchups.map((m) => (
                  <tr key={`${m.batter_id}-${m.bowler_id}`}>
                    <td className="p-3 text-white font-medium">{m.batter}</td>
                    <td className="p-3 text-slate-300">{m.bowler}</td>
                    <td className="p-3 text-slate-300">{m.balls}</td>
                    <td className="p-3 text-slate-300">{m.runs}</td>
                    <td className="p-3 text-rose-300 font-semibold">{m.dismissals}</td>
                    <td className="p-3 text-sky-300">{m.shrunk_strike_rate}</td>
                    <td className="p-3 text-amber-300">{m.confidence}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "partnerships" && (
        <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="p-3">Pair ({team})</th>
                <th className="p-3">Matches</th>
                <th className="p-3">Runs</th>
                <th className="p-3">Balls</th>
                <th className="p-3">Run Rate</th>
                <th className="p-3">Win % (When Batting)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {partnerships.map((p) => (
                <tr key={`${p.batter1}-${p.batter2}`}>
                  <td className="p-3 text-white font-medium">
                    {p.batter1} & {p.batter2}
                  </td>
                  <td className="p-3 text-slate-300">{p.matches}</td>
                  <td className="p-3 text-sky-300 font-semibold">{p.runs}</td>
                  <td className="p-3 text-slate-400">{p.balls}</td>
                  <td className="p-3 text-emerald-300">{p.run_rate}</td>
                  <td className="p-3 text-violet-300">{p.match_win_rate_when_batting}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "simulator" && (
        <div className="space-y-4">
          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-5 space-y-4">
            <h3 className="text-sm font-bold text-white">Tactical What-If Monte Carlo Simulator (Next 2 Overs)</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
              <label className="space-y-1">
                <span className="text-slate-400">Baseline Mean Runs (2 ov)</span>
                <input
                  type="number"
                  value={simCfg.baseline_mean_runs}
                  onChange={(e) => setSimCfg({ ...simCfg, baseline_mean_runs: Number(e.target.value) })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Alt Mean Runs (2 ov)</span>
                <input
                  type="number"
                  value={simCfg.alt_mean_runs}
                  onChange={(e) => setSimCfg({ ...simCfg, alt_mean_runs: Number(e.target.value) })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Alt Wicket Prob (2 ov)</span>
                <input
                  type="number"
                  step="0.05"
                  min="0"
                  max="1"
                  value={simCfg.alt_wicket_prob}
                  onChange={(e) => setSimCfg({ ...simCfg, alt_wicket_prob: Number(e.target.value) })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                />
              </label>
              <label className="space-y-1">
                <span className="text-slate-400">Simulations</span>
                <input
                  type="number"
                  step="500"
                  min="200"
                  max="20000"
                  value={simCfg.n_sim}
                  onChange={(e) => setSimCfg({ ...simCfg, n_sim: Number(e.target.value) })}
                  className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
                />
              </label>
            </div>
            <button
              type="button"
              onClick={runSimulation}
              className="rounded-xl bg-sky-500/20 border border-sky-500/40 px-4 py-2 text-xs font-semibold text-sky-300 hover:bg-sky-500/30"
            >
              Run Tactical Simulation
            </button>
            {simResult && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3">
                  <div className="font-semibold text-white">Baseline Strategy</div>
                  <div className="text-lg font-bold text-slate-200 mt-1">
                    {(simResult.baseline_strategy.mean_win_prob * 100).toFixed(1)}%
                  </div>
                  <div className="text-slate-400">
                    95% sampling CI: [{(simResult.baseline_strategy.sampling_ci_95[0] * 100).toFixed(1)}%,{" "}
                    {(simResult.baseline_strategy.sampling_ci_95[1] * 100).toFixed(1)}%]
                  </div>
                </div>
                <div className="rounded-xl border border-sky-500/30 bg-sky-500/10 p-3">
                  <div className="font-semibold text-sky-200">
                    Alternative Strategy (Δ {(simResult.expected_delta_win_prob * 100).toFixed(2)} pp)
                  </div>
                  <div className="text-lg font-bold text-sky-300 mt-1">
                    {(simResult.alternative_strategy.mean_win_prob * 100).toFixed(1)}%
                  </div>
                  <div className="text-slate-300">
                    95% sampling CI: [{(simResult.alternative_strategy.sampling_ci_95[0] * 100).toFixed(1)}%,{" "}
                    {(simResult.alternative_strategy.sampling_ci_95[1] * 100).toFixed(1)}%]
                  </div>
                </div>
              </div>
            )}
          </div>

          {decisions?.candidates && (
            <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="p-3">Candidate Decision</th>
                    <th className="p-3">Category</th>
                    <th className="p-3">Assumed 2 Overs</th>
                    <th className="p-3">Δ Win Prob</th>
                    <th className="p-3">Confidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {decisions.candidates.map((c: any) => (
                    <tr key={c.candidate}>
                      <td className="p-3 text-white font-medium">{c.candidate}</td>
                      <td className="p-3 text-slate-400">{c.category}</td>
                      <td className="p-3 text-slate-300">{c.assumed_next_2_overs}</td>
                      <td className={`p-3 font-semibold ${c.delta_win_prob >= 0 ? "text-emerald-300" : "text-rose-300"}`}>
                        {(c.delta_win_prob * 100).toFixed(2)} pp
                      </td>
                      <td className="p-3 text-amber-300">{c.confidence}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
