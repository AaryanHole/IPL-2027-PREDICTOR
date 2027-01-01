"""
Generate Phase 5 visualizations saved to reports/figures/phase5_*.png.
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


def generate_phase5_figures(
    exp1: dict[str, Any],
    exp2: dict[str, Any],
    conv: dict[str, Any],
    fig_dir: Path,
) -> list[str]:
    plt.style.use("seaborn-v0_8-whitegrid")

    sres = exp1["season_results"]
    years = [r["season_year"] for r in sres]

    # 1. Historical Champion Probability Comparison (MC vs Equal Baseline)
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    mc_p = [r["mc_champion_prob"] * 100 for r in sres]
    eq_p = [r["equal_prob"] * 100 for r in sres]
    ax.bar(years, mc_p, width=0.65, color="#1f77b4", alpha=0.88, label="Phase 4 MC P(Actual Champion)")
    ax.plot(years, eq_p, "r--o", linewidth=1.6, label="Equal-Probability Baseline (1/N)")
    ax.set_xticks(years)
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylabel("Predicted Probability (%)")
    ax.set_title("Pre-Season Predicted Probability of Actual IPL Champion (2010–2026)")
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase5_champion_prob_history.png")

    # 2. Season-wise Champion Ranking
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    ranks = [r["mc_champion_rank"] for r in sres]
    ax.bar(years, ranks, color=["#2ca02c" if rk <= 3 else "#ff7f0e" for rk in ranks])
    ax.axhline(3.0, color="#2ca02c", linestyle="--", linewidth=1, label="Top-3 cutoff")
    ax.set_xticks(years)
    ax.tick_params(axis="x", rotation=45)
    ax.set_yticks(range(1, 11))
    ax.invert_yaxis()
    ax.set_ylabel("Pre-Season Rank (1 = Favorite)")
    ax.set_title("Pre-Season Rank of Actual IPL Champion (Green = Top 3)")
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase5_champion_ranks.png")

    # 3. Playoff Qualification Coverage (Top-4 predicted vs Actual)
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    ov = [r["mc_playoff_top4_overlap"] for r in sres]
    ax.bar(years, ov, color="#4e79a7")
    ax.axhline(np.mean(ov), color="#d62728", linestyle="--", linewidth=1.2, label=f"Mean = {np.mean(ov):.2f} / 4")
    ax.set_xticks(years)
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylim(0, 4.4)
    ax.set_ylabel("Actual Playoff Teams in Pred Top 4")
    ax.set_title("Pre-Season Playoff Qualifier Coverage (Out of 4 Actual Qualifiers)")
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase5_playoff_coverage.png")

    # 4. Walk-Forward Match Prediction Performance by Season
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    lls = [exp2["per_season"][str(y)]["phase3_elo_baseline"]["log_loss"] for y in years]
    aucs = [exp2["per_season"][str(y)]["phase3_elo_baseline"]["roc_auc"] for y in years]
    axes[0].plot(years, lls, marker="o", color="#1f77b4")
    axes[0].axhline(0.69315, color="#cc3333", linestyle="--", linewidth=1, label="Coin flip (0.693)")
    axes[0].set_title("Walk-Forward Match Log Loss by Season")
    axes[0].set_ylabel("Log Loss (lower = better)")
    axes[0].tick_params(axis="x", rotation=45)
    axes[0].legend(fontsize=8)
    axes[1].plot(years, aucs, marker="s", color="#2ca02c")
    axes[1].axhline(0.50, color="#cc3333", linestyle="--", linewidth=1, label="Random (0.50)")
    axes[1].set_title("Walk-Forward Match ROC-AUC by Season")
    axes[1].set_ylabel("ROC-AUC (higher = better)")
    axes[1].tick_params(axis="x", rotation=45)
    axes[1].legend(fontsize=8)
    _save_fig(fig_dir / "phase5_match_eval_by_season.png")

    # 5. Baseline Comparison (Mean Log Score & Multi-class Brier)
    bc = exp1["baseline_comparison"]
    methods = list(bc.keys())
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    short = ["Equal", "Elo Softmax", "Win-Rate", "Phase 4 MC"]
    axes[0].bar(short, [bc[m]["mean_log_score"] for m in methods], color=["#999999", "#ff7f0e", "#2ca02c", "#1f77b4"])
    axes[0].set_title("Mean Champion Log Score (2010–2026, lower = better)")
    axes[0].set_ylabel("-log P(Actual Champion)")
    axes[1].bar(short, [bc[m]["mean_playoff_overlap_out_of_4"] for m in methods], color=["#999999", "#ff7f0e", "#2ca02c", "#1f77b4"])
    axes[1].set_title("Mean Playoff Overlap / 4 (higher = better)")
    axes[1].set_ylabel("Qualifiers Matched (of 4)")
    _save_fig(fig_dir / "phase5_baseline_comparison.png")

    # 6. 2026 Convergence (10k vs 20k vs 50k)
    by_n = conv["by_n_simulations"]
    ns = [10_000, 20_000, 50_000]
    top_teams = [t for t, _ in sorted(by_n["50000"]["champ_probs"].items(), key=lambda x: x[1], reverse=True)[:4]]
    fig, ax = plt.subplots(figsize=(8.8, 4.4))
    for t in top_teams:
        ax.plot([str(n) for n in ns], [by_n[str(n)]["champ_probs"][t] * 100 for n in ns], marker="o", linewidth=1.8, label=t)
    ax.set_xlabel("Simulation Count")
    ax.set_ylabel("Champion Probability (%)")
    ax.set_title("2026 Backtest Convergence — 10k vs 20k vs 50k Simulations")
    ax.legend(fontsize=8.5)
    _save_fig(fig_dir / "phase5_convergence_2026.png")

    # 7. Historical Points Table Reconstruction Validation (all 19 seasons)
    ptv = exp1["points_table_reconstruction_all_19_seasons"]["per_season"]
    fig, ax = plt.subplots(figsize=(10.5, 4.0))
    pyears = [r["season_year"] for r in ptv]
    pover = [r["top4_overlap_count"] for r in ptv]
    ax.bar(pyears, pover, color=["#2ca02c" if v == 4 else "#d62728" for v in pover])
    ax.set_xticks(pyears)
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylim(0, 4.5)
    ax.set_ylabel("Matched Playoff Teams (of 4)")
    ax.set_title("Canonical Points-Table & NRR Reconstruction vs Actual Playoff Teams (2008–2026)")
    _save_fig(fig_dir / "phase5_nrr_validation.png")

    return sorted(p.name for p in fig_dir.glob("phase5_*.png"))
