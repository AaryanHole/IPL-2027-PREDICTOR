import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../App";

const mockOverview = {
  historical_matches: 1243,
  seasons_covered: 19,
  date_range: { min: "2008-04-18", max: "2026-05-31" },
  participating_franchises: ["CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RCB", "RR", "SRH"],
  selected_model: "elo_baseline",
  model_version: "1.0.0",
  selected_model_holdout_2026: { n_matches: 72, log_loss: 0.69131, brier_score: 0.24908, roc_auc: 0.52099, accuracy: 0.5, ece: 0.12274 },
  latest_simulation: {
    scenario_id: "A_elo_baseline",
    n_simulations: 50000,
    seed: 42,
    champ_prob_sum: 1.0,
    team_results: [
      { team: "RCB", elo_input: 1566.77, champ_prob: 0.1387, champ_ci95_low: 0.1357, champ_ci95_high: 0.1418, final_prob: 0.265, playoff_prob: 0.482, q1_prob: 0.25, elim_prob: 0.23, q2_prob: 0.2, avg_points: 14.79, avg_position: 4.5, position_distribution: [0.1] },
    ],
  },
  simulation_config: { name: "Illustrative", season_year: 2027, is_illustrative: true, team_count: 10, fixture_count: 70 },
  data_freshness: "2026-05-31",
  disclaimer: "Simulated historical-baseline probabilities under an illustrative 70-match schedule. NOT official IPL 2027 predictions.",
  limitations: ["Modest predictive signal."],
};

describe("IPL 2027 Predictor Frontend", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders Overview page with live API data and disclaimer", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => mockOverview,
    } as Response);

    render(<App />);
    expect(screen.getByRole("heading", { name: /IPL 2027 Predictor/i })).toBeInTheDocument();
    expect(await screen.findByText(/Academic Baseline Disclaimer/i, {}, { timeout: 5000 })).toBeInTheDocument();
    expect(screen.getByText("1,243")).toBeInTheDocument();
  });

  it("handles API error gracefully", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 503,
      json: async () => ({ detail: "Artifact missing" }),
    } as Response);

    render(<App />);
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Artifact missing/i);
    });
  });

  it("navigates to Match Predictor and predicts match", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/overview")) {
        return { ok: true, json: async () => mockOverview } as Response;
      }
      if (url.includes("/matches/predict")) {
        return {
          ok: true,
          json: async () => ({
            team1: "RCB",
            team1_full_name: "Royal Challengers Bengaluru",
            team2: "CSK",
            team2_full_name: "Chennai Super Kings",
            team1_elo: 1566.8,
            team2_elo: 1468.0,
            elo_diff: 98.8,
            team1_win_prob: 0.56,
            team2_win_prob: 0.44,
            model_name: "elo_baseline",
            model_version: "1.0.0",
            features_used: ["elo_diff_pre"],
            contributing_context: { head_to_head: { matches: 30, wins: 12, losses: 18, win_pct: 40 }, elo_post_2026_diff: 131.6, career_win_pct_diff: -5, logit_scale: 1, elo_regression: 0.25 },
            explanation: "RCB modestly favored.",
            limitations: ["Modest signal."],
          }),
        } as Response;
      }
      return { ok: true, json: async () => ({}) } as Response;
    });

    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /Match Predictor/i }));
    const predictBtn = await screen.findByRole("button", { name: /Predict Match/i });
    fireEvent.click(predictBtn);
    await waitFor(() => {
      expect(screen.getByText("56.0%")).toBeInTheDocument();
      expect(screen.getByText("44.0%")).toBeInTheDocument();
    });
  });

  it("navigates to Simulator and displays configuration controls", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue({ ok: true, json: async () => mockOverview } as Response);
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: /Simulator/i }));
    expect(await screen.findByText(/Interactive Monte Carlo Simulator/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Run Simulation/i })).toBeInTheDocument();
  });
});
