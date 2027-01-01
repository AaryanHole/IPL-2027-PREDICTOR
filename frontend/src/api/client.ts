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
};
