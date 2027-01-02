import { useEffect, useState } from "react";
import { AlertCircle, Calendar, History, Sparkles } from "lucide-react";
import { ErrorView, LoadingView } from "../components/StateViews";

const TEAMS = ["CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RCB", "RR", "SRH"];

interface PredV2 {
  prediction_id: string;
  timestamp_utc: string;
  mode: string;
  model_name: string;
  team1: string;
  team2: string;
  team1_win_prob: number;
  team2_win_prob: number;
  toss_logit_shift: number;
  explanation: string;
}

export default function FixturesPage() {
  const [status, setStatus] = useState<Record<string, unknown> | null>(null);
  const [history, setHistory] = useState<PredV2[]>([]);
  const [team1, setTeam1] = useState("RCB");
  const [team2, setTeam2] = useState("GT");
  const [mode, setMode] = useState<"pre_toss" | "post_toss">("pre_toss");
  const [tossWinner, setTossWinner] = useState("RCB");
  const [tossDecision, setTossDecision] = useState<"bat" | "field">("field");
  const [useSquad, setUseSquad] = useState(true);
  const [latest, setLatest] = useState<PredV2 | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      const [sRes, hRes] = await Promise.all([
        fetch("/api/v1/fixtures/status").then((r) => r.json()),
        fetch("/api/v1/matches/predictions/history?limit=15").then((r) => r.json()),
      ]);
      setStatus(sRes);
      setHistory(hRes.predictions || []);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  useEffect(() => {
    void loadAll();
  }, []);

  const runPredict = async () => {
    setError(null);
    try {
      const res = await fetch("/api/v1/matches/predict-v2", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          team1,
          team2,
          mode,
          toss_winner: mode === "post_toss" ? tossWinner : null,
          toss_decision: mode === "post_toss" ? tossDecision : null,
          use_squad_adjustment: useSquad,
          save_to_history: true,
        }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Prediction failed");
      const out = (await res.json()) as PredV2;
      setLatest(out);
      await loadAll();
    } catch (e) {
      setError((e as Error).message);
    }
  };

  if (error) return <ErrorView message={error} />;
  if (!status) return <LoadingView label="Checking official IPL 2027 fixture status..." />;

  const win = status.expected_tournament_window as { start: string; end: string };

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-[#78350F] flex items-start gap-2.5">
        <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-[#B45309]" />
        <span>
          <strong>Official IPL 2027 Fixture Status:</strong>{" "}
          {status.official_schedule_published ? "Official verified schedule loaded." : "Not yet published by BCCI / iplt20.com. Zero fake fixtures invented — fallback uses illustrative 70-match proxy."}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="panel">
          <div className="kpi-label flex items-center gap-1.5"><Calendar className="h-3.5 w-3.5 text-[#0F766E]" /> Tournament Window</div>
          <div className="mt-1 text-lg font-semibold text-[#17212F]">{win?.start} → {win?.end}</div>
        </div>
        <div className="panel">
          <div className="kpi-label">Expected Matches</div>
          <div className="kpi-value">{String(status.expected_total_matches ?? 74)}</div>
        </div>
        <div className="panel">
          <div className="kpi-label">Fallback Mode</div>
          <div className="mt-1 text-sm font-medium text-[#B45309]">{String(status.fallback_mode || "official")}</div>
        </div>
      </div>

      <div className="panel space-y-4">
        <h2 className="text-lg font-semibold text-[#17212F]">Match Centre (Pre-Toss &amp; Post-Toss v2)</h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-5 items-end">
          <div>
            <label className="kpi-label block mb-1">Team 1</label>
            <select value={team1} onChange={(e) => setTeam1(e.target.value)} className="w-full rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#17212F]">
              {TEAMS.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className="kpi-label block mb-1">Team 2</label>
            <select value={team2} onChange={(e) => setTeam2(e.target.value)} className="w-full rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#17212F]">
              {TEAMS.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className="kpi-label block mb-1">Mode</label>
            <select value={mode} onChange={(e) => setMode(e.target.value as "pre_toss" | "post_toss")} className="w-full rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-2 text-sm text-[#17212F]">
              <option value="pre_toss">Pre-Toss (no leak)</option>
              <option value="post_toss">Post-Toss</option>
            </select>
          </div>
          <label className="flex items-center gap-2 text-xs text-[#475569] py-2.5">
            <input type="checkbox" checked={useSquad} onChange={(e) => setUseSquad(e.target.checked)} className="accent-[#0F766E]" />
            Include 2027 Squad
          </label>
          <button type="button" onClick={() => void runPredict()} className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#0F766E] px-4 py-2 text-sm font-semibold text-navy-950 hover:bg-sky-400">
            <Sparkles className="h-4 w-4" /> Predict v2
          </button>
        </div>

        {mode === "post_toss" && (
          <div className="flex flex-wrap gap-3 text-xs text-[#475569]">
            <select value={tossWinner} onChange={(e) => setTossWinner(e.target.value)} className="rounded-lg border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-1.5 text-[#17212F]">
              <option value={team1}>Toss: {team1}</option>
              <option value={team2}>Toss: {team2}</option>
            </select>
            <select value={tossDecision} onChange={(e) => setTossDecision(e.target.value as "bat" | "field")} className="rounded-lg border border-[#CBD5E1] bg-[#F8FAFC] px-3 py-1.5 text-[#17212F]">
              <option value="field">Chose to Field</option>
              <option value="bat">Chose to Bat</option>
            </select>
          </div>
        )}

        {latest && (
          <div className="rounded-xl border border-[#C6E2DC] bg-[#F8FAFC] p-4 text-sm text-[#17212F]">
            <strong>{latest.team1}: {(latest.team1_win_prob * 100).toFixed(1)}%</strong> vs <strong>{latest.team2}: {(latest.team2_win_prob * 100).toFixed(1)}%</strong>
            <div className="text-xs text-[#64748B] mt-1">{latest.explanation}</div>
          </div>
        )}
      </div>

      <div className="panel overflow-x-auto">
        <h3 className="text-sm font-semibold text-[#17212F] mb-3 flex items-center gap-1.5"><History className="h-4 w-4 text-[#0F766E]" /> Match Prediction History</h3>
        {history.length === 0 ? (
          <p className="text-xs text-[#64748B]">No predictions saved yet. Run a prediction above to record versioned history.</p>
        ) : (
          <table className="w-full text-xs">
            <thead className="text-[#64748B] border-b border-[#E3E8EF]">
              <tr>
                <th className="py-1.5 text-left">Matchup</th>
                <th className="py-1.5 text-left">Mode</th>
                <th className="py-1.5 text-left">Model</th>
                <th className="py-1.5 text-right">P(T1)</th>
                <th className="py-1.5 text-right">P(T2)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E8EDF2]">
              {history.map((h) => (
                <tr key={h.prediction_id}>
                  <td className="py-1.5 font-medium text-[#17212F]">{h.team1} vs {h.team2}</td>
                  <td className="py-1.5 text-[#64748B]">{h.mode}</td>
                  <td className="py-1.5 text-[#0F766E]">{h.model_name}</td>
                  <td className="py-1.5 text-right text-[#17212F]">{(h.team1_win_prob * 100).toFixed(1)}%</td>
                  <td className="py-1.5 text-right text-[#64748B]">{(h.team2_win_prob * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
