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
        <h2 className="text-lg font-semibold text-[#17212F]">IPL 2027 Squad Strength Leaderboard</h2>
        <p className="mb-4 text-xs text-[#64748B]">
          Verified post-retention (Nov 18, 2026) &amp; post-auction (Dec 16, 2026) snapshots. Uses diminishing-returns top-K weighting (not naive sums). Partial rosters are flagged.
        </p>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={lbData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
              <XAxis dataKey="team" stroke="#475569" />
              <YAxis domain={[40, 65]} stroke="#64748B" />
              <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#17212F", boxShadow: "0 4px 12px rgba(23,33,47,0.08)", borderRadius: 12 }} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Bar dataKey="Overall" fill="#0F766E" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Batting" fill="#0F766E" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Bowling" fill="#D97706" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="panel space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-[#17212F]">Squad Comparison</h3>
            <div className="flex items-center gap-2">
              <select value={cmpTeam1} onChange={(e) => setCmpTeam1(e.target.value)} className="rounded-lg border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1 text-xs text-[#17212F]">
                {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.team_id}</option>)}
              </select>
              <span className="text-xs text-slate-500">vs</span>
              <select value={cmpTeam2} onChange={(e) => setCmpTeam2(e.target.value)} className="rounded-lg border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1 text-xs text-[#17212F]">
                {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.team_id}</option>)}
              </select>
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cmpMetrics} layout="vertical" margin={{ left: 16 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E8EDF2" />
                <XAxis type="number" domain={[40, 68]} stroke="#64748B" />
                <YAxis type="category" dataKey="metric" stroke="#475569" width={135} tick={{ fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#FFFFFF", border: "1px solid #E3E8EF", color: "#17212F", boxShadow: "0 4px 12px rgba(23,33,47,0.08)", borderRadius: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="team1" name={cmpTeam1} fill="#0F766E" />
                <Bar dataKey="team2" name={cmpTeam2} fill="#a855f7" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-[#17212F]">Verified Squad Roster</h3>
            <select value={selected} onChange={(e) => setSelected(e.target.value)} className="rounded-lg border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1 text-xs text-[#17212F]">
              {teams.map((t) => <option key={t.team_id} value={t.team_id}>{t.team_id} ({t.strength.composition.squad_size_verified})</option>)}
            </select>
          </div>
          <div className="text-xs text-[#64748B]">
            Retained: {active.strength.composition.retained_count} · Traded: {active.strength.composition.traded_count} · Auction: {active.strength.composition.auction_count} · Overseas: {active.strength.composition.overseas_count} · Hist. Coverage: {active.strength.composition.historical_coverage_pct}%
          </div>
          <div className="max-h-64 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-white text-[#64748B] border-b border-[#E3E8EF]">
                <tr>
                  <th className="py-1.5 text-left">Player</th>
                  <th className="py-1.5 text-left">Role</th>
                  <th className="py-1.5 text-left">Type</th>
                  <th className="py-1.5 text-right">Rating</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E8EDF2]">
                {active.players.map((p) => (
                  <tr key={p.player_id}>
                    <td className="py-1.5 font-medium text-[#17212F]">
                      {p.player_name} {p.is_overseas && <span className="ml-1 rounded bg-[#EAF2F0] px-1 text-[10px] text-[#0F766E]">OS</span>}
                    </td>
                    <td className="py-1.5 text-[#64748B]">{p.role.replace("_", " ")}</td>
                    <td className="py-1.5 capitalize text-[#64748B]">{p.acquisition_type}</td>
                    <td className="py-1.5 text-right font-semibold text-[#15803D]">{p.overall_rating !== null ? p.overall_rating.toFixed(1) : "—"}</td>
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
