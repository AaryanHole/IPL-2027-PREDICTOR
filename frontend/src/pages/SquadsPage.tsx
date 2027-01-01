import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";

interface SquadTeam {
  team_id: string;
  strength: {
    overall_squad_strength: number;
    batting_strength: number;
    bowling_strength: number;
    allrounder_strength: number;
    squad_balance_score: number;
    uncertainty_level: string;
    composition: {
      squad_size_verified: number;
      retained_count: number;
      traded_count: number;
      auction_count: number;
      overseas_count: number;
      wicketkeeper_count: number;
      historical_coverage_pct: number;
    };
  };
  players: {
    player_id: string;
    player_name: string;
    acquisition_type: string;
    is_overseas: boolean;
    role: string;
    overall_rating: number | null;
    ipl_matches_prior: number;
  }[];
}

export default function SquadsPage() {
  const [teams, setTeams] = useState<SquadTeam[]>([]);
  const [selected, setSelected] = useState("RCB");
  const [cmpTeam1, setCmpTeam1] = useState("RCB");
  const [cmpTeam2, setCmpTeam2] = useState("MI");
  const [cmpMetrics, setCmpMetrics] = useState<{ metric: string; team1: number; team2: number }[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getSquads().then((r) => setTeams(r.teams as unknown as SquadTeam[])).catch((e: Error) => setError(e.message));
  }, []);

  useEffect(() => {
    if (cmpTeam1 === cmpTeam2) return;
    api.compareSquads(cmpTeam1, cmpTeam2).then((r) => setCmpMetrics(r.metrics)).catch(() => {});
  }, [cmpTeam1, cmpTeam2]);

  if (error) return <ErrorView message={error} />;
  if (!teams.length) return <LoadingView label="Loading verified IPL 2027 squads..." />;

  const active = teams.find((t) => t.team_id === selected) || teams[0];
  const lbData = teams.map((t) => ({
    team: t.team_id,
    Overall: t.strength.overall_squad_strength,
    Batting: t.strength.batting_strength,
    Bowling: t.strength.bowling_strength,
  }));

  return (
    <div className="space-y-6">
      <div className="panel">
        <h2 className="text-lg font-semibold text-white">IPL 2027 Squad Strength Leaderboard</h2>
        <p className="mb-4 text-xs text-slate-400">
          Verified post-retention (Nov 18, 2026) &amp; post-auction (Dec 16, 2026) snapshots. Uses diminishing-returns top-K weighting (not naive sums). Partial rosters are flagged.
        </p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={lbData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="team" stroke="#cbd5e1" />
              <YAxis domain={[40, 65]} stroke="#94a3b8" />
              <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="Overall" fill="#38bdf8" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Batting" fill="#10b981" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Bowling" fill="#f59e0b" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="panel space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-white">Squad Comparison</h3>
            <div className="flex items-center gap-2">
              <select value={cmpTeam1} onChange={(e) => setCmpTeam1(e.target.value)} className="rounded-lg border border-slate-700 bg-navy-800 px-2.5 py-1 text-xs text-white">
                {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.team_id}</option>)}
              </select>
              <span className="text-xs text-slate-500">vs</span>
              <select value={cmpTeam2} onChange={(e) => setCmpTeam2(e.target.value)} className="rounded-lg border border-slate-700 bg-navy-800 px-2.5 py-1 text-xs text-white">
                {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.team_id}</option>)}
              </select>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cmpMetrics} layout="vertical" margin={{ left: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" domain={[40, 68]} stroke="#94a3b8" />
                <YAxis type="category" dataKey="metric" stroke="#cbd5e1" width={135} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155", borderRadius: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="team1" name={cmpTeam1} fill="#38bdf8" />
                <Bar dataKey="team2" name={cmpTeam2} fill="#a855f7" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-white">Verified Squad Roster</h3>
            <select value={selected} onChange={(e) => setSelected(e.target.value)} className="rounded-lg border border-slate-700 bg-navy-800 px-2.5 py-1 text-xs text-white">
              {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.team_id} ({t.strength.composition.squad_size_verified})</option>)}
            </select>
          </div>
          <div className="text-xs text-slate-400">
            Retained: {active.strength.composition.retained_count} · Traded: {active.strength.composition.traded_count} · Auction: {active.strength.composition.auction_count} · Overseas: {active.strength.composition.overseas_count} · Hist. Coverage: {active.strength.composition.historical_coverage_pct}%
          </div>
          <div className="max-h-64 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-navy-900 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-1.5 text-left">Player</th>
                  <th className="py-1.5 text-left">Role</th>
                  <th className="py-1.5 text-left">Type</th>
                  <th className="py-1.5 text-right">Rating</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/50">
                {active.players.map((p) => (
                  <tr key={p.player_id}>
                    <td className="py-1.5 font-medium text-white">
                      {p.player_name} {p.is_overseas && <span className="ml-1 rounded bg-sky-500/20 px-1 text-[10px] text-sky-300">OS</span>}
                    </td>
                    <td className="py-1.5 text-slate-400">{p.role.replace("_", " ")}</td>
                    <td className="py-1.5 capitalize text-slate-400">{p.acquisition_type}</td>
                    <td className="py-1.5 text-right font-semibold text-emerald-400">{p.overall_rating !== null ? p.overall_rating.toFixed(1) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
