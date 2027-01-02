import { useEffect, useState } from "react";
import { api } from "../api/client";
import { ErrorView, LoadingView } from "../components/StateViews";

interface PlayerRec {
  player_id: string;
  display_name?: string;
  player_name: string;
  team_2027?: string | null;
  role: string;
  overall_rating: number | null;
  batting_rating: number | null;
  bowling_rating: number | null;
  ipl_matches_prior: number;
  bat_sr: number | null;
  bowl_econ: number | null;
}

export default function PlayersPage() {
  const [players, setPlayers] = useState<PlayerRec[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [teamFilter, setTeamFilter] = useState("");
  const [roleFilter, setRoleFilter] = useState("");
  const [p1, setP1] = useState<string>("");
  const [p2, setP2] = useState<string>("");
  const [cmp, setCmp] = useState<{ player1: PlayerRec; player2: PlayerRec; overall_rating_diff: number | null } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    api
      .getPlayers({ team: teamFilter || undefined, role: roleFilter || undefined, search: search || undefined, limit: 80 })
      .then((res) => {
        const list = res.players as unknown as PlayerRec[];
        setPlayers(list);
        setTotal(res.total_matching);
        if (!p1 && list.length >= 2) {
          setP1(list[0].player_id);
          setP2(list[1].player_id);
        }
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [teamFilter, roleFilter, search]);

  useEffect(() => {
    if (!p1 || !p2 || p1 === p2) return;
    api.comparePlayers(p1, p2).then((r) => setCmp(r as unknown as typeof cmp)).catch(() => {});
  }, [p1, p2]);

  if (error) return <ErrorView message={error} />;

  return (
    <div className="space-y-6">
      <div className="panel space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-semibold text-[#17212F]">Player Intelligence Engine</h2>
            <p className="text-xs text-[#64748B]">Shrinkage-adjusted historical IPL ratings (2008–2026). Showing {players.length} of {total} players.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <input
              placeholder="Search player..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-1.5 text-xs text-[#17212F]"
            />
            <select value={teamFilter} onChange={(e) => setTeamFilter(e.target.value)} className="rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1.5 text-xs text-[#17212F]">
              <option value="">All 2027 Teams</option>
              {["CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RCB", "RR", "SRH"].map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)} className="rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1.5 text-xs text-[#17212F]">
              <option value="">All Roles</option>
              <option value="batter">Batter</option>
              <option value="bowler">Bowler</option>
              <option value="allrounder">All-Rounder</option>
              <option value="wicketkeeper_batter">WK-Batter</option>
            </select>
          </div>
        </div>

        {loading ? (
          <LoadingView label="Loading player intelligence..." />
        ) : (
          <div className="max-h-96 overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-white text-[#64748B] border-b border-[#E3E8EF]">
                <tr>
                  <th className="py-2 text-left">Player</th>
                  <th className="py-2 text-left">2027 Team</th>
                  <th className="py-2 text-left">Role</th>
                  <th className="py-2 text-right">Matches</th>
                  <th className="py-2 text-right">Overall</th>
                  <th className="py-2 text-right">Bat</th>
                  <th className="py-2 text-right">Bowl</th>
                  <th className="py-2 text-right">SR / Econ</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E8EDF2]">
                {players.map((p) => (
                  <tr key={p.player_id} className="hover:bg-[#F3F5F7]">
                    <td className="py-2 font-medium text-[#17212F]">{p.display_name || p.player_name}</td>
                    <td className="py-2 text-[#0F766E]">{p.team_2027 || "—"}</td>
                    <td className="py-2 text-[#64748B]">{p.role.replace("_", " ")}</td>
                    <td className="py-2 text-right text-[#475569]">{p.ipl_matches_prior}</td>
                    <td className="py-2 text-right font-semibold text-[#15803D]">{p.overall_rating?.toFixed(1) ?? "—"}</td>
                    <td className="py-2 text-right text-[#475569]">{p.batting_rating?.toFixed(1) ?? "—"}</td>
                    <td className="py-2 text-right text-[#475569]">{p.bowling_rating?.toFixed(1) ?? "—"}</td>
                    <td className="py-2 text-right text-[#64748B]">
                      {p.bat_sr ? `${p.bat_sr.toFixed(1)}` : "—"} / {p.bowl_econ ? `${p.bowl_econ.toFixed(2)}` : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {cmp && (
        <div className="panel space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-[#17212F]">Head-to-Head Player Comparison</h3>
            <div className="flex items-center gap-2 text-xs">
              <select value={p1} onChange={(e) => setP1(e.target.value)} className="rounded-lg border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1 text-[#17212F]">
                {players.slice(0, 40).map((p) => <option key={p.player_id} value={p.player_id}>{p.display_name || p.player_name}</option>)}
              </select>
              <span className="text-slate-500">vs</span>
              <select value={p2} onChange={(e) => setP2(e.target.value)} className="rounded-lg border border-[#CBD5E1] bg-[#F8FAFC] px-2.5 py-1 text-[#17212F]">
                {players.slice(0, 40).map((p) => <option key={p.player_id} value={p.player_id}>{p.display_name || p.player_name}</option>)}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 text-xs">
            {[cmp.player1, cmp.player2].map((pl) => (
              <div key={pl.player_id} className="rounded-xl border border-[#E3E8EF] bg-[#F8FAFC] p-4 space-y-1">
                <div className="text-base font-bold text-[#17212F]">{pl.player_name}</div>
                <div className="text-[#64748B]">Role: {pl.role.replace("_", " ")} · Matches: {pl.ipl_matches_prior}</div>
                <div>Overall Rating: <strong className="text-[#0F766E]">{pl.overall_rating?.toFixed(1) ?? "—"}</strong></div>
                <div>Batting Rating: {pl.batting_rating?.toFixed(1) ?? "—"} (SR: {pl.bat_sr?.toFixed(1) ?? "—"})</div>
                <div>Bowling Rating: {pl.bowling_rating?.toFixed(1) ?? "—"} (Econ: {pl.bowl_econ?.toFixed(2) ?? "—"})</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
