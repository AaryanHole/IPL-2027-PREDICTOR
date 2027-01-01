"""
Generate Phase 4 publication-grade visualizations saved to reports/figures/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _save_fig(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()


def generate_phase4_figures(scenarios_output: dict[str, Any], fig_dir: Path) -> list[str]:
    """Generate all 6 required Phase 4 visualizations."""
    plt.style.use("seaborn-v0_8-whitegrid")
    base = scenarios_output["scenarios"]["A_elo_baseline"]
    team_res = base["team_results"]
    n_sim = base["n_simulations"]

    teams_desc = [r["team"] for r in team_res]
    teams_asc = teams_desc[::-1]
    res_map = {r["team"]: r for r in team_res}

    # 1. Championship Probability Comparison (with 95% Wilson sampling CI)
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    probs = [res_map[t]["champ_prob"] * 100 for t in teams_asc]
    err_lo = [(res_map[t]["champ_prob"] - res_map[t]["champ_ci95_low"]) * 100 for t in teams_asc]
    err_hi = [(res_map[t]["champ_ci95_high"] - res_map[t]["champ_prob"]) * 100 for t in teams_asc]
    ax.barh(teams_asc, probs, xerr=[err_lo, err_hi], capsize=3, color="#1f77b4", alpha=0.9)
    ax.axvline(10.0, color="#cc3333", linestyle="--", linewidth=1, label="Equal-strength benchmark (10%)")
    ax.set_xlabel("Simulated Championship Probability (%)")
    ax.set_title(f"IPL 2027 Illustrative Simulation — Championship Probabilities (n={n_sim:,}, 95% Sampling CI)")
    for i, p in enumerate(probs):
        ax.text(p + 0.35, i, f"{p:.2f}%", va="center", fontsize=8.5)
    ax.set_xlim(0, max(probs) + 3.5)
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase4_championship_probs.png")

    # 2. Playoff Qualification Probabilities
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    p_po = [res_map[t]["playoff_prob"] * 100 for t in teams_asc]
    ax.barh(teams_asc, p_po, color="#2ca02c", alpha=0.88)
    ax.axvline(40.0, color="#cc3333", linestyle="--", linewidth=1, label="Equal-strength benchmark (40%)")
    ax.set_xlabel("Top-4 Playoff Qualification Probability (%)")
    ax.set_title(f"IPL 2027 Illustrative Simulation — Playoff Qualification (n={n_sim:,})")
    for i, p in enumerate(p_po):
        ax.text(p + 0.6, i, f"{p:.1f}%", va="center", fontsize=8.5)
    ax.set_xlim(0, max(p_po) + 8)
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase4_playoff_probs.png")

    # 3. Final Appearance Probabilities
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    p_fin = [res_map[t]["final_prob"] * 100 for t in teams_asc]
    ax.barh(teams_asc, p_fin, color="#ff7f0e", alpha=0.9)
    ax.axvline(20.0, color="#cc3333", linestyle="--", linewidth=1, label="Equal-strength benchmark (20%)")
    ax.set_xlabel("Final Appearance Probability (%)")
    ax.set_title(f"IPL 2027 Illustrative Simulation — Final Appearance (n={n_sim:,})")
    for i, p in enumerate(p_fin):
        ax.text(p + 0.4, i, f"{p:.1f}%", va="center", fontsize=8.5)
    ax.set_xlim(0, max(p_fin) + 5)
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase4_final_probs.png")

    # 4. Finishing Position Distribution Heatmap (1..10)
    pos_mat = np.array([res_map[t]["position_distribution"] for t in teams_desc]) * 100
    fig, ax = plt.subplots(figsize=(9.2, 6.2))
    im = ax.imshow(pos_mat, cmap="YlGnBu", aspect="auto")
    ax.set_xticks(range(len(teams_desc)))
    ax.set_xticklabels([f"#{i+1}" for i in range(len(teams_desc))])
    ax.set_yticks(range(len(teams_desc)))
    ax.set_yticklabels(teams_desc)
    for i in range(len(teams_desc)):
        for j in range(len(teams_desc)):
            ax.text(j, i, f"{pos_mat[i, j]:.1f}%", ha="center", va="center", fontsize=7.5)
    fig.colorbar(im, ax=ax, label="Probability (%)")
    ax.set_xlabel("League Finishing Position")
    ax.set_title("Simulated League-Stage Finishing Position Distribution (Scenario A)")
    _save_fig(fig_dir / "phase4_position_distribution.png")

    # 5. Sensitivity Scenario Comparison (A–F)
    summary = scenarios_output["cross_scenario_summary"]
    s_ids = ["A_elo_baseline", "B_rating_uncertainty", "C_higher_variance", "D_neutral_equal", "E_no_regression", "F_standard_logistic_elo"]
    short_labels = ["A: Base", "B: Noise=50", "C: Var=0.6", "D: Neutral", "E: NoReg", "F: StdLog"]
    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    x = np.arange(len(summary))
    w = 0.13
    for idx, (sid, lbl) in enumerate(zip(s_ids, short_labels)):
        vals = [r["probs_by_scenario"][sid] * 100 for r in summary]
        ax.bar(x + (idx - 2.5) * w, vals, w, label=lbl)
    ax.axhline(10.0, color="#cc3333", linestyle="--", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_xticklabels([r["team"] for r in summary])
    ax.set_ylabel("Championship Probability (%)")
    ax.set_title("Championship Probability Sensitivity Across Scenarios A–F (Illustrative Config)")
    ax.legend(fontsize=8, ncol=3)
    _save_fig(fig_dir / "phase4_scenario_comparison.png")

    # 6. Convergence Chart (Top 5 teams from Scenario A)
    trace = base["convergence_trace"]
    xs = [pt["n_simulations"] for pt in trace]
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    for t in teams_desc[:5]:
        ys = [pt["champ_probs"][t] * 100 for pt in trace]
        ax.plot(xs, ys, marker="o", linewidth=1.8, label=t)
    ax.set_xscale("log")
    ax.set_xlabel("Number of Simulations (log scale)")
    ax.set_ylabel("Running Championship Probability (%)")
    ax.set_title("Monte Carlo Convergence — Top 5 Teams (Scenario A)")
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase4_convergence.png")

    return sorted(p.name for p in fig_dir.glob("phase4_*.png"))
