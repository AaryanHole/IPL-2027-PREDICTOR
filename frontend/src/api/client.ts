import type {
  MatchPredictResponse,
  OverviewResponse,
  ScenariosResponse,
  SimulationJobResponse,
  SimulationResultsResponse,
  TeamDetailResponse,
  TeamSummary,
} from "../types/api";

const API_BASE = "/api/v1";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      msg = errBody.detail || errBody.message || msg;
    } catch {
      // keep status message
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: () => fetchJson<OverviewResponse>("/overview"),
  getTeams: () => fetchJson<{ teams: TeamSummary[] }>("/teams"),
  getTeamDetail: (teamId: string) => fetchJson<TeamDetailResponse>(`/teams/${teamId}`),
  predictMatch: (payload: { team1: string; team2: string; elo_regression?: number; logit_scale?: number }) =>
    fetchJson<MatchPredictResponse>("/matches/predict", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getScenarios: () => fetchJson<ScenariosResponse>("/simulation/scenarios"),
  runSimulation: (payload: { n_simulations: number; seed: number; scenario_id: string; no_result_prob: number }) =>
    fetchJson<SimulationJobResponse>("/simulation/run", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getSimulationJob: (jobId: string) => fetchJson<SimulationJobResponse>(`/simulation/jobs/${jobId}`),
  getSimulationResults: (jobId: string) => fetchJson<SimulationResultsResponse>(`/simulation/jobs/${jobId}/results`),
  getHistoricalSummary: () => fetchJson<Record<string, unknown>>("/historical/summary"),
  getHistoricalSeasons: () => fetchJson<{ seasons: Record<string, unknown>[] }>("/historical/seasons"),
  getHistoricalModelPerf: () => fetchJson<Record<string, unknown>>("/historical/model-performance"),
  getModelsCatalog: () => fetchJson<Record<string, unknown>>("/models"),
  getModelsPerformance: () => fetchJson<Record<string, unknown>>("/models/performance"),
  getModelsCalibration: () => fetchJson<Record<string, unknown>>("/models/calibration"),
  getModelsLimitations: () => fetchJson<{ predictive_signal_note: string; limitations: string[] }>("/models/limitations"),
  getPlayers: (params: { team?: string; role?: string; search?: string; limit?: number } = {}) => {
    const qs = new URLSearchParams();
    if (params.team) qs.set("team", params.team);
    if (params.role) qs.set("role", params.role);
    if (params.search) qs.set("search", params.search);
    if (params.limit) qs.set("limit", String(params.limit));
    const q = qs.toString();
    return fetchJson<{ total_matching: number; players: Record<string, unknown>[] }>(`/players${q ? `?${q}` : ""}`);
  },
  comparePlayers: (player1: string, player2: string) =>
    fetchJson<{ player1: Record<string, unknown>; player2: Record<string, unknown>; overall_rating_diff: number | null }>(
      `/players/compare?player1=${encodeURIComponent(player1)}&player2=${encodeURIComponent(player2)}`
    ),
  getSquads: () => fetchJson<{ metadata: Record<string, unknown>; teams: Record<string, unknown>[] }>("/squads"),
  compareSquads: (team1: string, team2: string) =>
    fetchJson<{ team1: Record<string, unknown>; team2: Record<string, unknown>; metrics: { metric: string; team1: number; team2: number }[] }>(
      `/squads/compare?team1=${encodeURIComponent(team1)}&team2=${encodeURIComponent(team2)}`
    ),
  getUpdatedPredictions: () => fetchJson<Record<string, unknown>>("/simulation/updated-predictions"),
  getRobustness: () => fetchJson<Record<string, unknown>>("/analytics/robustness"),
  getUncertainty: () => fetchJson<Record<string, unknown>>("/analytics/uncertainty"),
};
