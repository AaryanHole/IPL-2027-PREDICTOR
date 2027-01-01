import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  ChevronLeft,
  ChevronRight,
  Pause,
  Play,
  RotateCcw,
  SkipForward,
  Zap,
} from "lucide-react";
import {
  Area,
  AreaChart,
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

interface ReplayMatchItem {
  match_id: string;
  season_year: number;
  date: string;
  stage: string | null;
  team1: string;
  team2: string;
  venue: string;
  outcome_type: string;
  winner: string | null;
  super_over_occurred: boolean;
  total_runs: number;
}

interface TimelineStep {
  seq: number;
  innings_number: number;
  overs_str: string;
  score: string;
  runs: number;
  wickets: number;
  target: number | null;
  rrr: number | null;
  crr: number;
  win_prob_team1: number;
  win_prob_team2: number;
  event_label: string;
  is_wicket: boolean;
  runs_total: number;
  batting_team: string;
  bowling_team: string;
  batter: string;
  bowler: string;
  batter_runs_so_far: number;
  batter_balls_so_far: number;
  bowler_figures_so_far: string;
  is_super_over: boolean;
}

interface MomentumPoint {
  seq: number;
  overs_str: string;
  momentum: number;
  is_wicket: boolean;
}

interface ReplayPayload {
  source: string;
  is_live: boolean;
  model_name: string;
  actual_winner: string | null;
  deliveries_count: number;
  match_state: {
    match_id: string;
    date: string;
    venue: string;
    team1: string;
    team2: string;
    has_super_over: boolean;
    innings: Record<string, any>;
    summary: Record<string, string>;
  };
  timeline: TimelineStep[];
  momentum: {
    window_balls: number;
    points: MomentumPoint[];
    largest_swing: MomentumPoint | null;
  };
  analytics: Record<string, any>;
}

type TabKey = "timeline" | "scorecard" | "partnerships" | "scenario" | "metrics";

export default function MatchIntelligencePage() {
  const [matches, setMatches] = useState<ReplayMatchItem[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [replay, setReplay] = useState<ReplayPayload | null>(null);
  const [cursor, setCursor] = useState<number>(0);
  const [playing, setPlaying] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<TabKey>("timeline");
  const [error, setError] = useState<string>("");
  const [metrics, setMetrics] = useState<any>(null);
  const [liveHealth, setLiveHealth] = useState<any>(null);
  const [refreshMsg, setRefreshMsg] = useState<string>("");
  const [scenarioReq, setScenarioReq] = useState({
    team1: "RCB",
    team2: "GT",
    batting_team: "RCB",
    innings_number: 2,
    runs: 120,
    wickets_remaining: 6,
    balls_remaining: 36,
    target: 185,
  });
  const [scenarioRes, setScenarioRes] = useState<any>(null);

  useEffect(() => {
    fetch("/api/v1/match-intelligence/matches?limit=30")
      .then((r) => r.json())
      .then((d) => {
        const list: ReplayMatchItem[] = d.matches ?? [];
        setMatches(list);
        if (list.length > 0) setSelectedId(list[0].match_id);
      })
      .catch(() => setError("Failed to load historical match list."));

    fetch("/api/v1/match-intelligence/model-metrics")
      .then((r) => r.json())
      .then((d) => setMetrics(d))
      .catch(() => {});

    fetch("/api/v1/match-intelligence/live/providers/health")
      .then((r) => r.json())
      .then((d) => setLiveHealth(d))
      .catch(() => {});
  }, []);

  const refreshLiveFeeds = async () => {
    setRefreshMsg("");
    try {
      const r = await fetch("/api/v1/match-intelligence/live/providers/refresh", { method: "POST" });
      const d = await r.json();
      setRefreshMsg(d.message || "Refresh complete.");
      const h = await fetch("/api/v1/match-intelligence/live/providers/health").then((x) => x.json());
      setLiveHealth(h);
    } catch {
      setRefreshMsg("Provider refresh failed; offline historical replay remains active.");
    }
  };

  useEffect(() => {
    if (!selectedId) return;
    setPlaying(false);
    setError("");
    fetch(`/api/v1/match-intelligence/replay/${selectedId}`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then((d: ReplayPayload) => {
        setReplay(d);
        setCursor(Math.max(0, d.timeline.length - 1));
      })
      .catch((e) => setError(`Failed to load replay for match ${selectedId}: ${e.message}`));
  }, [selectedId]);

  useEffect(() => {
    if (!playing || !replay) return;
    const id = window.setInterval(() => {
      setCursor((prev) => {
        if (prev >= replay.timeline.length - 1) {
          setPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 350);
    return () => window.clearInterval(id);
  }, [playing, replay]);

  const currentStep = replay?.timeline[cursor] ?? null;

  const chartData = useMemo(() => {
    if (!replay) return [];
    return replay.timeline.slice(0, cursor + 1).map((t) => ({
      seq: t.seq,
      label: `I${t.innings_number} ${t.overs_str}`,
      p1: Number((t.win_prob_team1 * 100).toFixed(1)),
      p2: Number((t.win_prob_team2 * 100).toFixed(1)),
      score: t.score,
      event: t.event_label,
    }));
  }, [replay, cursor]);

  const momentumSlice = useMemo(() => {
    if (!replay) return [];
    const slice = replay.momentum.points.slice(0, cursor + 1);
    return slice.slice(-36);
  }, [replay, cursor]);

  const runScenario = async () => {
    try {
      const r = await fetch("/api/v1/match-intelligence/scenario", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(scenarioReq),
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      setScenarioRes(await r.json());
    } catch {
      setError("Scenario evaluation failed. Check inputs.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-white flex items-center gap-2">
            <Activity className="h-6 w-6 text-sky-400" />
            Match Intelligence & Replay
          </h2>
          <p className="text-sm text-slate-400 mt-0.5">
            Ball-by-ball state reconstruction, dynamic win probability, partnerships, and momentum analytics.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full border border-amber-500/40 bg-amber-500/10 px-3 py-1 text-xs font-medium text-amber-300">
            HISTORICAL REPLAY · CRICSHEET (NOT LIVE)
          </span>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* Optional Free Live Provider Status (Phase 11) */}
      <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="font-semibold text-white">Live Feed Providers (Free-Only Policy)</span>
            <span className="rounded-full border border-slate-700 bg-slate-800 px-2.5 py-0.5 text-[10px] font-semibold text-slate-300">
              {liveHealth?.any_live_provider_healthy ? "PERIODIC SCORECARD" : "HISTORICAL REPLAY FALLBACK"}
            </span>
          </div>
          <div className="flex flex-wrap gap-3 text-[11px] text-slate-400">
            {(liveHealth?.providers ?? []).map((p: any) => (
              <span key={p.provider}>
                <strong className="text-slate-200">{p.provider}</strong>:{" "}
                {p.configured ? (p.healthy ? "connected" : "degraded") : "not configured"} · quota{" "}
                {p.quota?.used_today ?? 0}/{p.quota?.daily_limit ?? 0}
              </span>
            ))}
          </div>
          {refreshMsg && <div className="text-[11px] text-sky-300">{refreshMsg}</div>}
        </div>
        <button
          type="button"
          onClick={refreshLiveFeeds}
          className="rounded-xl border border-slate-700 bg-slate-800/80 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700 shrink-0"
        >
          Refresh Providers
        </button>
      </div>

      {/* Match selector & playback controls */}
      <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center gap-3">
          <label className="text-xs font-semibold uppercase tracking-wide text-slate-400 shrink-0">
            Historical Match
          </label>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="flex-1 rounded-xl border border-slate-700 bg-slate-900/90 px-3 py-2 text-sm text-slate-100"
          >
            {matches.map((m) => (
              <option key={m.match_id} value={m.match_id}>
                {m.date} · {m.team1} vs {m.team2} {m.stage ? `(${m.stage})` : ""} — Winner: {m.winner ?? m.outcome_type}
                {m.super_over_occurred ? " [Super Over]" : ""}
              </option>
            ))}
          </select>
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => {
                setPlaying(false);
                setCursor(0);
              }}
              className="rounded-lg border border-slate-700 bg-slate-800/80 p-2 text-slate-200 hover:bg-slate-700"
              title="Restart"
            >
              <RotateCcw className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => {
                setPlaying(false);
                setCursor((c) => Math.max(0, c - 1));
              }}
              className="rounded-lg border border-slate-700 bg-slate-800/80 p-2 text-slate-200 hover:bg-slate-700"
              title="Previous delivery"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setPlaying((p) => !p)}
              className="rounded-lg border border-sky-500/40 bg-sky-500/20 px-3 py-2 text-xs font-semibold text-sky-300 hover:bg-sky-500/30 flex items-center gap-1"
            >
              {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {playing ? "Pause" : "Play"}
            </button>
            <button
              type="button"
              onClick={() => {
                setPlaying(false);
                setCursor((c) => (replay ? Math.min(replay.timeline.length - 1, c + 1) : 0));
              }}
              className="rounded-lg border border-slate-700 bg-slate-800/80 p-2 text-slate-200 hover:bg-slate-700"
              title="Next delivery"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => {
                setPlaying(false);
                if (replay) setCursor(Math.max(0, replay.timeline.length - 1));
              }}
              className="rounded-lg border border-slate-700 bg-slate-800/80 p-2 text-slate-200 hover:bg-slate-700"
              title="Jump to end"
            >
              <SkipForward className="h-4 w-4" />
            </button>
          </div>
        </div>

        {replay && (
          <div className="space-y-1">
            <input
              type="range"
              min={0}
              max={Math.max(0, replay.timeline.length - 1)}
              value={cursor}
              onChange={(e) => {
                setPlaying(false);
                setCursor(Number(e.target.value));
              }}
              className="w-full accent-sky-400"
            />
            <div className="flex justify-between text-[11px] text-slate-400">
              <span>
                Delivery {cursor + 1} / {replay.timeline.length}
              </span>
              <span>Model: {replay.model_name}</span>
              <span>Actual Winner: {replay.actual_winner ?? "N/A"}</span>
            </div>
          </div>
        )}
      </div>

      {/* Live-style Scorecard */}
      {replay && currentStep && (
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="md:col-span-2 rounded-2xl border border-slate-800/80 bg-gradient-to-br from-slate-900 to-navy-900 p-5">
            <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
              <span>
                {replay.match_state.venue} · {replay.match_state.date}
              </span>
              <span>
                Innings {currentStep.innings_number}
                {currentStep.is_super_over ? " (Super Over)" : ""}
              </span>
            </div>
            <div className="flex items-baseline justify-between mt-2">
              <div>
                <div className="text-3xl font-bold text-white">
                  {currentStep.batting_team} {currentStep.score}
                </div>
                <div className="text-sm text-slate-400 mt-1">
                  Overs: <span className="text-slate-200 font-medium">{currentStep.overs_str}</span> · CRR:{" "}
                  <span className="text-slate-200 font-medium">{currentStep.crr.toFixed(2)}</span>
                  {currentStep.target ? (
                    <>
                      {" "}
                      · Target: <span className="text-sky-300 font-medium">{currentStep.target}</span>
                      {currentStep.rrr !== null ? ` · RRR: ${currentStep.rrr.toFixed(2)}` : ""}
                    </>
                  ) : null}
                </div>
              </div>
              <span
                className={`rounded-xl px-3 py-1.5 text-sm font-bold ${
                  currentStep.is_wicket
                    ? "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                    : currentStep.runs_total >= 4
                    ? "bg-emerald-500/20 text-emerald-300 border border-emerald-500/40"
                    : "bg-slate-800 text-slate-200 border border-slate-700"
                }`}
              >
                {currentStep.event_label}
              </span>
            </div>
            <div className="mt-4">
              <div className="flex justify-between text-xs font-medium mb-1">
                <span className="text-sky-300">
                  {replay.match_state.team1}: {(currentStep.win_prob_team1 * 100).toFixed(1)}%
                </span>
                <span className="text-violet-300">
                  {replay.match_state.team2}: {(currentStep.win_prob_team2 * 100).toFixed(1)}%
                </span>
              </div>
              <div className="h-2.5 w-full rounded-full overflow-hidden bg-slate-800 flex">
                <div
                  className="bg-sky-500 transition-all duration-200"
                  style={{ width: `${currentStep.win_prob_team1 * 100}%` }}
                />
                <div
                  className="bg-violet-500 transition-all duration-200"
                  style={{ width: `${currentStep.win_prob_team2 * 100}%` }}
                />
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4 flex flex-col justify-center">
            <div className="text-xs uppercase tracking-wide text-slate-400">On Strike</div>
            <div className="text-lg font-bold text-white mt-1 truncate">{currentStep.batter}</div>
            <div className="text-sm text-sky-300 font-medium mt-0.5">
              {currentStep.batter_runs_so_far} ({currentStep.batter_balls_so_far}b)
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4 flex flex-col justify-center">
            <div className="text-xs uppercase tracking-wide text-slate-400">Bowler ({currentStep.bowling_team})</div>
            <div className="text-lg font-bold text-white mt-1 truncate">{currentStep.bowler}</div>
            <div className="text-sm text-violet-300 font-medium mt-0.5">
              Figures: {currentStep.bowler_figures_so_far}
            </div>
          </div>
        </div>
      )}

      {/* Charts: Win Probability + Momentum */}
      {replay && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4">
            <h3 className="text-sm font-semibold text-white mb-3">
              Dynamic Win Probability ({replay.match_state.team1} %)
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="label" tick={{ fill: "#94a3b8", fontSize: 10 }} minTickGap={24} />
                  <YAxis domain={[0, 100]} tick={{ fill: "#94a3b8", fontSize: 11 }} unit="%" />
                  <Tooltip
                    contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  />
                  <ReferenceLine y={50} stroke="#64748b" strokeDasharray="4 4" />
                  <Area type="monotone" dataKey="p1" name={`${replay.match_state.team1} %`} stroke="#38bdf8" fill="#0ea5e9" fillOpacity={0.2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4">
            <h3 className="text-sm font-semibold text-white mb-3">
              Rolling Momentum (Last 12 Balls, Recent Window)
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={momentumSlice}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="overs_str" tick={{ fill: "#94a3b8", fontSize: 10 }} minTickGap={12} />
                  <YAxis domain={[-10, 10]} tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 8 }}
                  />
                  <ReferenceLine y={0} stroke="#64748b" />
                  <Bar dataKey="momentum" name="Momentum">
                    {momentumSlice.map((entry) => (
                      <Cell
                        key={entry.seq}
                        fill={entry.is_wicket ? "#f43f5e" : entry.momentum >= 0 ? "#10b981" : "#f59e0b"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Detail Tabs */}
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["timeline", "Ball-by-Ball Timeline"],
            ["scorecard", "Batting & Bowling"],
            ["partnerships", "Partnerships"],
            ["scenario", "What-If Scenario"],
            ["metrics", "Model Validation"],
          ] as [TabKey, string][]
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setActiveTab(key)}
            className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition-colors ${
              activeTab === key
                ? "bg-sky-500/20 text-sky-300 border border-sky-500/40"
                : "bg-slate-900/70 text-slate-400 border border-slate-800 hover:text-slate-100"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === "timeline" && replay && (
        <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="p-3">Inn / Over</th>
                <th className="p-3">Event</th>
                <th className="p-3">Batter</th>
                <th className="p-3">Bowler</th>
                <th className="p-3">Score</th>
                <th className="p-3">{replay.match_state.team1} Win %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {replay.timeline
                .slice(Math.max(0, cursor - 15), cursor + 1)
                .reverse()
                .map((row) => (
                  <tr key={row.seq} className="hover:bg-slate-800/40">
                    <td className="p-3 text-slate-300">
                      I{row.innings_number} {row.overs_str}
                    </td>
                    <td className="p-3 font-semibold text-white">{row.event_label}</td>
                    <td className="p-3 text-slate-300">{row.batter}</td>
                    <td className="p-3 text-slate-400">{row.bowler}</td>
                    <td className="p-3 text-slate-200 font-medium">{row.score}</td>
                    <td className="p-3 text-sky-300">{(row.win_prob_team1 * 100).toFixed(1)}%</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === "scorecard" && replay && (
        <div className="space-y-4">
          {Object.entries(replay.analytics).map(([innKey, data]) => (
            <div key={innKey} className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4 space-y-4">
              <h4 className="text-sm font-bold text-white">
                Innings {innKey}: {data.batting.batting_team} (Pressure: {data.pressure.pressure_index}/100 ·{" "}
                {data.pressure.pressure_level})
              </h4>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="py-2 pr-2">Batter</th>
                        <th className="py-2 px-2">R</th>
                        <th className="py-2 px-2">B</th>
                        <th className="py-2 px-2">4s/6s</th>
                        <th className="py-2 pl-2">SR</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/50">
                      {data.batting.batters.map((b: any) => (
                        <tr key={b.player_id}>
                          <td className="py-1.5 pr-2 text-slate-200">{b.name}</td>
                          <td className="py-1.5 px-2 font-semibold text-white">{b.runs}</td>
                          <td className="py-1.5 px-2 text-slate-400">{b.balls}</td>
                          <td className="py-1.5 px-2 text-slate-400">
                            {b.fours}/{b.sixes}
                          </td>
                          <td className="py-1.5 pl-2 text-sky-300">{b.strike_rate}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="py-2 pr-2">Bowler</th>
                        <th className="py-2 px-2">O</th>
                        <th className="py-2 px-2">R</th>
                        <th className="py-2 px-2">W</th>
                        <th className="py-2 pl-2">Econ</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/50">
                      {data.bowling.bowlers.map((b: any) => (
                        <tr key={b.player_id}>
                          <td className="py-1.5 pr-2 text-slate-200">{b.name}</td>
                          <td className="py-1.5 px-2 text-slate-400">{b.overs}</td>
                          <td className="py-1.5 px-2 text-slate-300">{b.runs_conceded}</td>
                          <td className="py-1.5 px-2 font-semibold text-emerald-300">{b.wickets}</td>
                          <td className="py-1.5 pl-2 text-violet-300">{b.economy}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === "partnerships" && replay && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {Object.entries(replay.analytics).map(([innKey, data]) => (
            <div key={innKey} className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4 space-y-2">
              <h4 className="text-sm font-bold text-white">
                Innings {innKey} · {data.partnerships.batting_team} ({data.partnerships.count} stands)
              </h4>
              {data.partnerships.partnerships.map((p: any, i: number) => (
                <div key={i} className="flex items-center justify-between rounded-xl bg-slate-900/70 px-3 py-2 text-xs">
                  <span className="text-slate-300">
                    #{p.wicket_number} {p.batter1_name} & {p.batter2_name}
                  </span>
                  <span className="font-semibold text-sky-300">
                    {p.runs} ({p.balls}b, RR {p.run_rate})
                  </span>
                </div>
              ))}
            </div>
          ))}
        </div>
      )}

      {activeTab === "scenario" && (
        <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-5 space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <Zap className="h-4 w-4 text-amber-400" />
            In-Match What-If State Estimator
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <label className="space-y-1">
              <span className="text-slate-400">Runs Scored</span>
              <input
                type="number"
                value={scenarioReq.runs}
                onChange={(e) => setScenarioReq({ ...scenarioReq, runs: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
              />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Target</span>
              <input
                type="number"
                value={scenarioReq.target}
                onChange={(e) => setScenarioReq({ ...scenarioReq, target: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
              />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Wickets Left</span>
              <input
                type="number"
                min={0}
                max={10}
                value={scenarioReq.wickets_remaining}
                onChange={(e) => setScenarioReq({ ...scenarioReq, wickets_remaining: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
              />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Balls Left</span>
              <input
                type="number"
                min={0}
                max={120}
                value={scenarioReq.balls_remaining}
                onChange={(e) => setScenarioReq({ ...scenarioReq, balls_remaining: Number(e.target.value) })}
                className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-white"
              />
            </label>
          </div>
          <button
            type="button"
            onClick={runScenario}
            className="rounded-xl bg-sky-500/20 border border-sky-500/40 px-4 py-2 text-xs font-semibold text-sky-300 hover:bg-sky-500/30"
          >
            Estimate Win Probability
          </button>
          {scenarioRes && (
            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-4 text-sm text-slate-200 space-y-1">
              <div>
                <strong>{scenarioRes.batting_team}</strong> win probability:{" "}
                <span className="text-sky-300 font-bold">{(scenarioRes.batting_team_prob * 100).toFixed(1)}%</span>{" "}
                (Heuristic baseline: {(scenarioRes.heuristic_baseline_batting_prob * 100).toFixed(1)}%)
              </div>
              <div className="text-xs text-slate-400">
                Needs {scenarioRes.runs_needed} runs · RRR {scenarioRes.required_run_rate ?? "N/A"} · Model:{" "}
                {scenarioRes.model_name}
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === "metrics" && metrics?.model_evaluation && (
        <div className="rounded-2xl border border-slate-800/80 bg-navy-900/70 p-4 overflow-x-auto space-y-3">
          <div className="text-sm font-bold text-white">
            Chronological In-Match Model Validation (Selected: {metrics.model_evaluation.selected_model})
          </div>
          <table className="w-full text-xs text-left">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="p-2">Model</th>
                <th className="p-2">Val 2022–25 LL</th>
                <th className="p-2">Val AUC</th>
                <th className="p-2">Val Brier</th>
                <th className="p-2">2026 Holdout LL</th>
                <th className="p-2">2026 AUC</th>
                <th className="p-2">2026 Brier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {Object.entries(metrics.model_evaluation.models).map(([name, m]: [string, any]) => (
                <tr key={name}>
                  <td className="p-2 font-semibold text-white">{name}</td>
                  <td className="p-2 text-sky-300">{m.val_2022_2025.log_loss}</td>
                  <td className="p-2 text-emerald-300">{m.val_2022_2025.roc_auc}</td>
                  <td className="p-2 text-slate-300">{m.val_2022_2025.brier_score}</td>
                  <td className="p-2 text-sky-300">{m.holdout_2026.log_loss}</td>
                  <td className="p-2 text-emerald-300">{m.holdout_2026.roc_auc}</td>
                  <td className="p-2 text-slate-300">{m.holdout_2026.brier_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
