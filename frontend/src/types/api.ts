export interface TeamSimResult {
  team: string;
  elo_input: number;
  champ_prob: number;
  champ_ci95_low: number;
  champ_ci95_high: number;
  final_prob: number;
  playoff_prob: number;
  q1_prob: number;
  elim_prob: number;
  q2_prob: number;
  avg_points: number;
  avg_position: number;
  position_distribution: number[];
}

export interface OverviewResponse {
  historical_matches: number;
  seasons_covered: number;
  date_range: { min: string; max: string };
  participating_franchises: string[];
  selected_model: string;
  model_version: string;
  selected_model_holdout_2026: {
    n_matches: number;
    log_loss: number;
    brier_score: number;
    roc_auc: number;
    accuracy: number;
    ece: number;
  };
  latest_simulation: {
    scenario_id: string;
    n_simulations: number;
    seed: number;
    champ_prob_sum: number;
    team_results: TeamSimResult[];
  };
  simulation_config: {
    name: string;
    season_year: number;
    is_illustrative: boolean;
    team_count: number;
    fixture_count: number;
  };
  data_freshness: string;
  disclaimer: string;
  limitations: string[];
}

export interface TeamSummary {
  team_id: string;
  full_name: string;
  color: string;
  elo_post_2026: number;
  elo_regressed_2027: number;
  decisive_matches: number;
  wins: number;
  win_pct: number;
  runs_per_inn: number | null;
  bat_strike_rate: number | null;
  bowl_economy: number | null;
  bowl_dot_pct: number | null;
  wkts_per_inn: number | null;
}

export interface TeamDetailResponse {
  summary: TeamSummary;
  elo_history: { season_year: number; date: string; elo: number }[];
  season_performance: { season_year: number; matches: number; wins: number; win_pct: number }[];
  recent_form: Record<string, string | number | null>;
  venue_performance: { venue_id: string; venue_canonical: string; matches: number; wins: number; win_pct: number }[];
  head_to_head: { opponent: string; matches: number; wins: number; losses: number; win_pct: number }[];
}

export interface MatchPredictResponse {
  team1: string;
  team1_full_name: string;
  team2: string;
  team2_full_name: string;
  team1_elo: number;
  team2_elo: number;
  elo_diff: number;
  team1_win_prob: number;
  team2_win_prob: number;
  model_name: string;
  model_version: string;
  features_used: string[];
  contributing_context: {
    head_to_head: { matches: number; wins: number; losses: number; win_pct: number };
    elo_post_2026_diff: number;
    career_win_pct_diff: number;
    logit_scale: number;
    elo_regression: number;
  };
  explanation: string;
  limitations: string[];
}

export interface SimulationJobResponse {
  job_id: string;
  status: "queued" | "running" | "completed" | "failed";
  config: {
    n_simulations: number;
    seed: number;
    scenario_id: string;
    no_result_prob: number;
    is_illustrative: boolean;
  };
  created_at_utc: string;
  completed_at_utc: string | null;
  error: string | null;
}

export interface SimulationResultsResponse {
  job_id: string;
  scenario_id: string;
  is_illustrative: boolean;
  n_simulations: number;
  seed: number;
  champ_prob_sum: number;
  team_results: TeamSimResult[];
}

export interface ScenariosResponse {
  scenarios: Record<string, { label: string; description: string; n_simulations: number; team_results: TeamSimResult[] }>;
  cross_scenario_summary: {
    team: string;
    baseline_prob: number;
    min_across_scenarios: number;
    max_across_scenarios: number;
    spread_across_scenarios: number;
    probs_by_scenario: Record<string, number>;
  }[];
}
