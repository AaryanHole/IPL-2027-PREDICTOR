import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import type { TeamDetailResponse, TeamSummary } from "../types/api";
import { ErrorView, LoadingView } from "../components/StateViews";

export default function TeamAnalyticsPage() {
  const [teams, setTeams] = useState<TeamSummary[]>([]);
  const [selected, setSelected] = useState<string>("RCB");
  const [detail, setDetail] = useState<TeamDetailResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getTeams().then((r) => setTeams(r.teams)).catch((e: Error) => setError(e.message));
  }, []);

  useEffect(() => {
    setDetail(null);
    api.getTeamDetail(selected).then(setDetail).catch((e: Error) => setError(e.message));
  }, [selected]);

  if (error) return <ErrorView message={error} />;

  return (
    <div className="space-y-6">
      <div className="panel flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold text-white">Team Historical Analytics</h2>
          <p className="text-xs text-slate-400">Select an active IPL franchise to explore Elo trajectory, season win rates, venues, and H2H records.</p>
        </div>
        <select
          aria-label="Select franchise"
          value={selected}
          onChange={(e) => setSelected(e.target.value)}
          className="rounded-xl border border-slate-700 bg-navy-800 px-4 py-2 text-sm text-white focus:border-sky-500 focus:outline-none"
        >
          {(teams.length ? teams : [{ team_id: "RCB", full_name: "Royal Challengers Bengaluru" } as TeamSummary]).map((t) => (
            <option key={t.team_id} value={t.team_id}>
              {t.team_id} — {t.full_name}
            </option>
          ))}
        </select>
      </div>

      {!detail ? (
        <LoadingView label={`Loading analytics for ${selected}...`} />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
            <div className="panel">
              <div className="kpi-label">Post-2026 Elo</div>
              <div className="kpi-value">{detail.summary.elo_post_2026.toFixed(1)}</div>
            </div>
            <div className="panel">
              <div className="kpi-label">Career Win %</div>
              <div className="kpi-value">{detail.summary.win_pct.toFixed(1)}%</div>
              <div className="text-xs text-slate-400">{detail.summary.wins}/{detail.summary.decisive_matches}</div>
            </div>
            <div className="panel">
              <div className="kpi-label">Runs / Innings</div>
              <div className="kpi-value">{detail.summary.runs_per_inn?.toFixed(1) ?? "—"}</div>
            </div>
            <div className="panel">
              <div className="kpi-label">Bat Strike Rate</div>
              <div className="kpi-value">{detail.summary.bat_strike_rate?.toFixed(1) ?? "—"}</div>
            </div>
            <div className="panel">
              <div className="kpi-label">Bowl Economy</div>
              <div className="kpi-value">{detail.summary.bowl_economy?.toFixed(2) ?? "—"}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="panel">
              <h3 className="text-sm font-semibold text-white mb-3">Season-End Elo History</h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={detail.elo_history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="season_year" stroke="#94a3b8" />
                    <YAxis domain={["auto", "auto"]} stroke="#94a3b8" />
                    <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
                    <Line type="monotone" dataKey="elo" stroke="#38bdf8" strokeWidth={2.5} dot={{ r: 3 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="panel">
              <h3 className="text-sm font-semibold text-white mb-3">Season-Wise Win %</h3>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={detail.season_performance}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="season_year" stroke="#94a3b8" />
                    <YAxis stroke="#94a3b8" tickFormatter={(v) => `${v}%`} />
                    <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
                    <Bar dataKey="win_pct" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="panel">
              <h3 className="text-sm font-semibold text-white mb-3">Head-to-Head vs Active Rivals</h3>
              <table className="w-full text-sm">
                <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2 text-left">Opponent</th>
                    <th className="py-2 text-right">Matches</th>
                    <th className="py-2 text-right">W–L</th>
                    <th className="py-2 text-right">Win %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {detail.head_to_head.map((r) => (
                    <tr key={r.opponent}>
                      <td className="py-2 font-medium text-white">{r.opponent}</td>
                      <td className="py-2 text-right text-slate-300">{r.matches}</td>
                      <td className="py-2 text-right text-slate-400">{r.wins}–{r.losses}</td>
                      <td className="py-2 text-right font-semibold text-sky-400">{r.win_pct.toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="panel">
              <h3 className="text-sm font-semibold text-white mb-3">Top Venue Performance (≥ 5 Matches)</h3>
              <table className="w-full text-sm">
                <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2 text-left">Venue</th>
                    <th className="py-2 text-right">Matches</th>
                    <th className="py-2 text-right">Win %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {detail.venue_performance.map((v) => (
                    <tr key={v.venue_id}>
                      <td className="py-2 text-slate-200 truncate max-w-[220px]">{v.venue_canonical}</td>
                      <td className="py-2 text-right text-slate-400">{v.matches}</td>
                      <td className="py-2 text-right font-semibold text-emerald-400">{v.win_pct.toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
