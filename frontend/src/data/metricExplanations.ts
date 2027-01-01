export interface MetricDefinition {
  key: string;
  label: string;
  technicalTerm: string;
  measures: string;
  calculation: string;
  interpretation: string;
  betterDirection: "higher" | "lower" | "closer_to_actual" | "context";
  sampleNote: string;
  limitation: string;
}

export const METRIC_EXPLANATIONS: Record<string, MetricDefinition> = {
  elo: {
    key: "elo",
    label: "Team Elo Rating",
    technicalTerm: "Elo Rating (Chronological)",
    measures: "Relative team strength updated after every completed historical IPL match.",
    calculation: "Ratings start at 1500 and move up after wins or down after losses, weighted by opponent strength.",
    interpretation: "Higher Elo means stronger historical form. A 100-point gap roughly implies ~64% expected win rate in a pure Elo curve.",
    betterDirection: "higher",
    sampleNote: "Computed from 1,243 canonical IPL matches (2008–2026) with season-start regression toward the mean.",
    limitation: "Team Elo alone reacts slowly to major auction overhauls, injuries, or venue-specific matchups.",
  },
  log_loss: {
    key: "log_loss",
    label: "Chronological Validation Log Loss",
    technicalTerm: "Log Loss (Cross-Entropy)",
    measures: "How accurate and well-calibrated predicted win probabilities are against actual outcomes.",
    calculation: "Penalizes confident wrong predictions logarithmically; a 50/50 coin flip scores 0.693.",
    interpretation: "Lower is better. Scores well below 0.693 indicate genuine predictive signal beyond guessing.",
    betterDirection: "lower",
    sampleNote: "Evaluated strictly out-of-sample on future seasons (never randomly shuffled).",
    limitation: "Pre-match T20 cricket has high variance; small holdout seasons (n≈72 matches) carry wide uncertainty.",
  },
  brier_score: {
    key: "brier_score",
    label: "Probability Error (Brier Score)",
    technicalTerm: "Brier Score",
    measures: "Average squared difference between predicted win probability and actual outcome (0 or 1).",
    calculation: "Mean of (predicted probability − actual result)². A constant 50% forecast scores 0.250.",
    interpretation: "Lower is better (0.000 is perfect forecasting).",
    betterDirection: "lower",
    sampleNote: "Reported alongside Log Loss and ROC-AUC on held-out IPL seasons.",
    limitation: "Less harsh than Log Loss on extreme overconfident errors, so both metrics are shown together.",
  },
  ece: {
    key: "ece",
    label: "Calibration Gap (ECE)",
    technicalTerm: "Expected Calibration Error",
    measures: "How closely predicted confidence matches actual win frequency.",
    calculation: "Bins predictions (e.g., 50–60%) and takes the weighted gap between average confidence and true win rate.",
    interpretation: "Lower is better. If a model says 60%, teams should actually win about 60% of the time.",
    betterDirection: "lower",
    sampleNote: "Sensitivity depends on the number of matches in each probability bin.",
    limitation: "Can fluctuate noisily on single-season samples under 100 matches.",
  },
  shrinkage: {
    key: "shrinkage",
    label: "Small-Sample Adjustment (Shrinkage)",
    technicalTerm: "Empirical Bayes Shrinkage",
    measures: "Prevents tiny samples (e.g., 6 balls faced) from distorting player strike rates or bowling economies.",
    calculation: "Blends each player's raw stat with a league/position baseline prior using a fixed ball weight (e.g., 60 balls).",
    interpretation: "Raw stats with few balls move closer to average; veterans with 300+ balls stay nearly unchanged.",
    betterDirection: "context",
    sampleNote: "Always shown alongside raw stats, ball counts, and confidence tiers.",
    limitation: "Assumes the average player prior is reasonable; unusually explosive newcomers may initially look understated.",
  },
  mc_ci: {
    key: "mc_ci",
    label: "Simulation Sampling Range",
    technicalTerm: "Monte Carlo 95% Sampling CI",
    measures: "Statistical wiggle caused purely by running a finite number of random tournament simulations.",
    calculation: "Mean simulated probability ± 1.96 × standard error across N random runs.",
    interpretation: "Narrower ranges mean more stable simulation counts — NOT higher real-world certainty.",
    betterDirection: "lower",
    sampleNote: "Shrinks as simulation count increases (e.g., 10,000 → 50,000 runs).",
    limitation: "Does NOT capture real-world model error, injuries, toss luck, or unconfirmed squads.",
  },
  nrr: {
    key: "nrr",
    label: "Net Run Rate (NRR)",
    technicalTerm: "Net Run Rate",
    measures: "Scoring pace minus conceding pace per over across a team's tournament matches.",
    calculation: "(Runs scored ÷ overs faced) − (runs conceded ÷ overs bowled); all-out teams count as full quota overs.",
    interpretation: "Higher positive NRR wins points-table tiebreakers between teams on equal points.",
    betterDirection: "higher",
    sampleNote: "Phase 5 reconstructs historical NRR from canonical ball-by-ball data (Super Overs excluded).",
    limitation: "Simulated future-season NRR is an approximate empirical proxy, never an official league value.",
  },
  squad_strength: {
    key: "squad_strength",
    label: "Squad Strength Score",
    technicalTerm: "Composite Squad Strength",
    measures: "Aggregates verified batting, bowling, all-rounder depth, phase coverage, and overseas balance.",
    calculation: "Weighted combination of role-adjusted player intelligence metrics prior to the target season.",
    interpretation: "Higher indicates stronger overall historical talent across the confirmed core roster.",
    betterDirection: "higher",
    sampleNote: "Computed from 131 verified 2027 squad entries (102 matched to historical Cricsheet IDs).",
    limitation: "Uncapped/new players retain missing historical stats rather than zeroed ratings; PBKS & RR rosters are partial.",
  },
  win_probability: {
    key: "win_probability",
    label: "Win Probability",
    technicalTerm: "Dynamic Match Win Probability",
    measures: "Estimated chance a team wins from the current match state.",
    calculation: "Regularized Logistic Regression trained chronologically on IPL states (runs, wickets left, balls left, RRR, resources).",
    interpretation: "Always bounded 0–100% and symmetric (both teams sum to 100%).",
    betterDirection: "context",
    sampleNote: "Locked 2026 holdout: Log Loss 0.5304, ROC-AUC 0.8028.",
    limitation: "Does not incorporate pitch wear, dew, swing/seam, or field placements absent from Cricsheet.",
  },
  tactical_sim: {
    key: "tactical_sim",
    label: "Tactical Comparison",
    technicalTerm: "What-If 2-Over Strategy Simulation",
    measures: "Compares expected win probability between a baseline approach and a hypothetical alternative over the next 2 overs.",
    calculation: "Runs seeded Monte Carlo draws of runs and wicket risk through the Phase 10 in-match probability model.",
    interpretation: "Positive Δ means higher average win probability under the assumed risk/reward tradeoff.",
    betterDirection: "higher",
    sampleNote: "Displays Monte Carlo sampling range separately from execution risk.",
    limitation: "Hypothetical scenarios are exploratory estimates, not guaranteed causal outcomes.",
  },
};

export const METRIC_LIST: MetricDefinition[] = Object.values(METRIC_EXPLANATIONS);
