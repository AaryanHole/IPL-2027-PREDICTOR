import { useState } from "react";
import { ArrowLeftRight, Sparkles } from "lucide-react";
import { api } from "../api/client";
import type { MatchPredictResponse } from "../types/api";
import { ErrorView } from "../components/StateViews";

const TEAMS = ["CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RCB", "RR", "SRH"];

export default function MatchPredictorPage() {
  const [team1, setTeam1] = useState("RCB");
  const [team2, setTeam2] = useState("CSK");
  const [eloReg, setEloReg] = useState(0.25);
  const [result, setResult] = useState<MatchPredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runPredict = async (t1 = team1, t2 = team2, reg = eloReg) => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.predictMatch({ team1: t1, team2: t2, elo_regression: reg });
      setResult(res);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const swapTeams = () => {
    const next1 = team2;
    const next2 = team1;
    setTeam1(next1);
    setTeam2(next2);
    if (result) {
      void runPredict(next1, next2, eloReg);
    }
  };

  return (
    <div className="space-y-6">
      <div className="panel space-y-4">
        <div>
          <h2 className="text-lg font-semibold text-white">Pre-Toss Match Winner Predictor</h2>
          <p className="text-xs text-slate-400">Uses the selected symmetric Phase 3 Elo baseline model. Swapping teams exactly reverses probabilities.</p>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-4 items-end">
          <div>
            <label className="kpi-label block mb-1" htmlFor="t1-select">Team 1</label>
            <select
              id="t1-select"
              value={team1}
              onChange={(e) => setTeam1(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-navy-800 px-3 py-2.5 text-sm text-white"
            >
              {TEAMS.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>

          <div className="flex justify-center">
            <button
              type="button"
              onClick={swapTeams}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/70 px-4 py-2.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
            >
              <ArrowLeftRight className="h-4 w-4" />
              Swap Teams
            </button>
          </div>

          <div>
            <label className="kpi-label block mb-1" htmlFor="t2-select">Team 2</label>
            <select
              id="t2-select"
              value={team2}
              onChange={(e) => setTeam2(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-navy-800 px-3 py-2.5 text-sm text-white"
            >
              {TEAMS.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => void runPredict()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-sky-500 px-4 py-2.5 text-sm font-semibold text-navy-950 hover:bg-sky-400 disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Predicting..." : "Predict Match"}
          </button>
        </div>

        <div className="flex items-center gap-4 text-xs text-slate-400">
          <label htmlFor="elo-reg">Inter-season Elo regression (α = {eloReg.toFixed(2)})</label>
          <input
            id="elo-reg"
            type="range"
            min="0"
            max="0.75"
            step="0.05"
            value={eloReg}
            onChange={(e) => setEloReg(parseFloat(e.target.value))}
            className="w-48 accent-sky-400"
          />
        </div>
      </div>

      {error && <ErrorView message={error} />}

      {result && (
        <div className="panel space-y-5">
          <div className="grid grid-cols-3 items-center text-center gap-2">
            <div>
              <div className="text-2xl font-bold text-sky-400">{result.team1}</div>
              <div className="text-xs text-slate-400">{result.team1_full_name}</div>
              <div className="mt-1 text-3xl font-bold text-white">{(result.team1_win_prob * 100).toFixed(1)}%</div>
              <div className="text-xs text-slate-400">Elo {result.team1_elo.toFixed(1)}</div>
            </div>
            <div className="text-xs text-slate-500 uppercase tracking-widest">
              <div>Elo Diff</div>
              <div className="mt-1 text-lg font-semibold text-slate-200">{result.elo_diff >= 0 ? "+" : ""}{result.elo_diff.toFixed(1)}</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-violet-400">{result.team2}</div>
              <div className="text-xs text-slate-400">{result.team2_full_name}</div>
              <div className="mt-1 text-3xl font-bold text-white">{(result.team2_win_prob * 100).toFixed(1)}%</div>
              <div className="text-xs text-slate-400">Elo {result.team2_elo.toFixed(1)}</div>
            </div>
          </div>

          <div className="h-4 w-full overflow-hidden rounded-full bg-slate-800 flex">
            <div className="bg-sky-500 transition-all duration-300" style={{ width: `${result.team1_win_prob * 100}%` }} />
            <div className="bg-violet-500 transition-all duration-300" style={{ width: `${result.team2_win_prob * 100}%` }} />
          </div>

          <p className="text-sm text-slate-300">{result.explanation}</p>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 text-xs text-slate-400">
            <div className="rounded-xl border border-slate-800 bg-navy-950/60 p-3">
              <div className="font-semibold text-slate-200 mb-1">Historical Context (Non-Model)</div>
              <div>H2H ({result.team1} vs {result.team2}): {result.contributing_context.head_to_head.wins}–{result.contributing_context.head_to_head.losses} ({result.contributing_context.head_to_head.win_pct}%)</div>
              <div>Model: {result.model_name} v{result.model_version} · Features: {result.features_used.join(", ")}</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-navy-950/60 p-3">
              <div className="font-semibold text-slate-200 mb-1">Limitations</div>
              <ul className="list-disc pl-4 space-y-0.5">
                {result.limitations.map((l) => <li key={l}>{l}</li>)}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
