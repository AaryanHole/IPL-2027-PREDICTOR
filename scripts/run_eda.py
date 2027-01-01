#!/usr/bin/env python3
"""
Reproducible Phase 2 Exploratory Data Analysis (EDA) script.

Reads canonical Phase 1 Parquet tables (data/processed/) and produces:
  - reports/eda_stats.json (exact verified statistics for all 14 analyses)
  - reports/figures/*.png (clean, readable visualizations)

Does NOT claim causal relationships or generate IPL 2027 predictions.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.feature_engineering.aggregators import aggregate_match_innings_stats  # noqa: E402
from src.feature_engineering.constants import get_franchise_key  # noqa: E402


def _save_fig(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()


def run_eda(repo_root: Path) -> dict[str, Any]:
    processed_dir = repo_root / "data" / "processed"
    reports_dir = repo_root / "reports"
    fig_dir = reports_dir / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    matches = pd.read_parquet(processed_dir / "matches.parquet")
    deliveries = pd.read_parquet(processed_dir / "deliveries.parquet")

    matches["team1_key"] = [
        get_franchise_key(f, c) for f, c in zip(matches["team1_franchise_id"], matches["team1_current_franchise_id"])
    ]
    matches["team2_key"] = [
        get_franchise_key(f, c) for f, c in zip(matches["team2_franchise_id"], matches["team2_current_franchise_id"])
    ]

    team_inn, team_phase, player_bat, player_bowl = aggregate_match_innings_stats(deliveries)

    # 1 & 2 & 13: Team winning % (both franchise_key continuous and raw historical franchise_id)
    decisive = matches.loc[matches["outcome_type"] == "normal"].copy()
    decisive["winner_key"] = np.where(
        decisive["winner_raw"] == decisive["team1_raw"], decisive["team1_key"], decisive["team2_key"]
    )
    all_apps = pd.concat(
        [
            decisive[["match_id", "season_year", "team1_key", "winner_key"]].rename(columns={"team1_key": "team_key"}),
            decisive[["match_id", "season_year", "team2_key", "winner_key"]].rename(columns={"team2_key": "team_key"}),
        ],
        ignore_index=True,
    )
    all_apps["won"] = (all_apps["team_key"] == all_apps["winner_key"]).astype(int)
    team_win_summary = (
        all_apps.groupby("team_key", as_index=False)
        .agg(decisive_matches=("match_id", "count"), wins=("won", "sum"))
    )
    team_win_summary["win_pct"] = (team_win_summary["wins"] / team_win_summary["decisive_matches"] * 100).round(2)
    team_win_summary = team_win_summary.sort_values("win_pct", ascending=False)

    # Historical raw franchise ID breakdown (keeps DD, KXIP, RCB_BLR distinct)
    hist_apps = pd.concat(
        [
            decisive[["match_id", "team1_franchise_id", "winner_franchise_id"]].rename(
                columns={"team1_franchise_id": "franchise_id"}
            ),
            decisive[["match_id", "team2_franchise_id", "winner_franchise_id"]].rename(
                columns={"team2_franchise_id": "franchise_id"}
            ),
        ],
        ignore_index=True,
    )
    hist_apps["won"] = (hist_apps["franchise_id"] == hist_apps["winner_franchise_id"]).astype(int)
    hist_summary = (
        hist_apps.groupby("franchise_id", as_index=False)
        .agg(decisive_matches=("match_id", "count"), wins=("won", "sum"))
    )
    hist_summary["win_pct"] = (hist_summary["wins"] / hist_summary["decisive_matches"] * 100).round(2)
    hist_summary = hist_summary.sort_values("win_pct", ascending=False)

    # Season-wise win % (continuous active franchises)
    season_team = (
        all_apps.groupby(["season_year", "team_key"], as_index=False)
        .agg(matches=("match_id", "count"), wins=("won", "sum"))
    )
    season_team["win_pct"] = (season_team["wins"] / season_team["matches"] * 100).round(1)

    # 3 & 4: Team batting & bowling summary
    match_team_map = {}
    for r in matches.itertuples(index=False):
        match_team_map[(r.match_id, r.team1_raw)] = r.team1_key
        match_team_map[(r.match_id, r.team2_raw)] = r.team2_key

    team_inn["bat_key"] = [match_team_map.get((m, t), "UNKNOWN") for m, t in zip(team_inn["match_id"], team_inn["batting_team_raw"])]
    team_inn["bowl_key"] = [match_team_map.get((m, t), "UNKNOWN") for m, t in zip(team_inn["match_id"], team_inn["bowling_team_raw"])]

    team_bat_summary = (
        team_inn.groupby("bat_key", as_index=False)
        .agg(innings=("match_id", "count"), runs=("runs_scored", "sum"), balls=("batter_balls", "sum"), wickets=("wickets_lost", "sum"), boundaries=("boundaries", "sum"))
    )
    team_bat_summary["runs_per_inn"] = (team_bat_summary["runs"] / team_bat_summary["innings"]).round(2)
    team_bat_summary["strike_rate"] = (team_bat_summary["runs"] / team_bat_summary["balls"] * 100).round(2)
    team_bat_summary["boundary_pct"] = (team_bat_summary["boundaries"] / team_bat_summary["balls"] * 100).round(2)
    team_bat_summary = team_bat_summary.sort_values("runs_per_inn", ascending=False)

    team_bowl_summary = (
        team_inn.groupby("bowl_key", as_index=False)
        .agg(innings=("match_id", "count"), runs_conceded=("runs_conceded_bowler", "sum"), legal_balls=("legal_balls", "sum"), wickets=("bowler_wickets", "sum"), dot_balls=("dot_balls", "sum"))
    )
    team_bowl_summary["economy"] = (team_bowl_summary["runs_conceded"] / team_bowl_summary["legal_balls"] * 6).round(2)
    team_bowl_summary["dot_pct"] = (team_bowl_summary["dot_balls"] / team_bowl_summary["legal_balls"] * 100).round(2)
    team_bowl_summary["wkts_per_inn"] = (team_bowl_summary["wickets"] / team_bowl_summary["innings"]).round(2)
    team_bowl_summary = team_bowl_summary.sort_values("economy", ascending=True)

    # 5 & 6: Top player batting & bowling
    pbat_tot = (
        player_bat.groupby("player_id", as_index=False)
        .agg(player_name=("player_name", "first"), innings=("match_id", "count"), runs=("runs", "sum"), balls=("balls_faced", "sum"), dismissals=("dismissals", "sum"), fours=("fours", "sum"), sixes=("sixes", "sum"))
    )
    pbat_tot["sr"] = np.where(pbat_tot["balls"] > 0, (pbat_tot["runs"] / pbat_tot["balls"] * 100).round(2), np.nan)
    pbat_tot["avg"] = np.where(pbat_tot["dismissals"] > 0, (pbat_tot["runs"] / pbat_tot["dismissals"]).round(2), np.nan)
    top_batters = pbat_tot.sort_values("runs", ascending=False).head(15)

    pbowl_tot = (
        player_bowl.groupby("player_id", as_index=False)
        .agg(player_name=("player_name", "first"), innings=("match_id", "count"), wickets=("wickets", "sum"), runs=("runs_conceded", "sum"), legal_balls=("legal_balls", "sum"), dots=("dot_balls", "sum"))
    )
    pbowl_tot["economy"] = np.where(pbowl_tot["legal_balls"] > 0, (pbowl_tot["runs"] / pbowl_tot["legal_balls"] * 6).round(2), np.nan)
    pbowl_tot["bowl_sr"] = np.where(pbowl_tot["wickets"] > 0, (pbowl_tot["legal_balls"] / pbowl_tot["wickets"]).round(2), np.nan)
    top_bowlers = pbowl_tot.sort_values("wickets", ascending=False).head(15)

    # 7, 8, 9: Phase-wise analysis (Powerplay, Middle, Death)
    phase_summary = (
        team_phase.groupby("phase", as_index=False)
        .agg(runs=("runs", "sum"), legal_balls=("legal_balls", "sum"), wickets=("wickets", "sum"), boundaries=("boundaries", "sum"), dot_balls=("dot_balls", "sum"))
    )
    phase_summary["rpo"] = (phase_summary["runs"] / phase_summary["legal_balls"] * 6).round(2)
    phase_summary["boundary_pct"] = (phase_summary["boundaries"] / phase_summary["legal_balls"] * 100).round(2)
    phase_summary["dot_pct"] = (phase_summary["dot_balls"] / phase_summary["legal_balls"] * 100).round(2)
    phase_order = {"pp": 0, "mid": 1, "death": 2}
    phase_summary = phase_summary.sort_values("phase", key=lambda s: s.map(phase_order))

    # Season scoring trend (avg 1st-innings score)
    inn1 = team_inn[team_inn["innings_number"] == 1].merge(matches[["match_id", "season_year", "venue_id", "venue_canonical"]], on="match_id")
    season_scoring = inn1.groupby("season_year", as_index=False).agg(matches=("match_id", "count"), avg_inn1_score=("runs_scored", "mean"))
    season_scoring["avg_inn1_score"] = season_scoring["avg_inn1_score"].round(2)

    # 10: Venue analysis (top venues with >= 20 matches)
    venue_scores = inn1.groupby(["venue_id", "venue_canonical"], as_index=False).agg(matches=("match_id", "count"), avg_inn1_score=("runs_scored", "mean"))
    inn1_winner = matches[["match_id", "venue_id", "outcome_type", "winner_raw"]].merge(
        team_inn[team_inn["innings_number"] == 1][["match_id", "batting_team_raw"]], on="match_id"
    )
    inn1_winner = inn1_winner[inn1_winner["outcome_type"] == "normal"].copy()
    inn1_winner["bat_first_win"] = (inn1_winner["winner_raw"] == inn1_winner["batting_team_raw"]).astype(int)
    venue_chase = inn1_winner.groupby("venue_id", as_index=False).agg(decisive=("match_id", "count"), bat_first_wins=("bat_first_win", "sum"))
    venue_chase["chase_win_pct"] = ((1 - venue_chase["bat_first_wins"] / venue_chase["decisive"]) * 100).round(2)
    venue_summary = venue_scores.merge(venue_chase, on="venue_id", how="left").sort_values("matches", ascending=False)
    venue_summary["avg_inn1_score"] = venue_summary["avg_inn1_score"].round(2)

    # 11: Head-to-head matrix for active 10 franchises
    active_teams = sorted(["CSK", "DC", "GT", "KKR", "LSG", "MI", "PBKS", "RCB", "RR", "SRH"])
    h2h_records = []
    dec_active = decisive[decisive["team1_key"].isin(active_teams) & decisive["team2_key"].isin(active_teams)]
    for t1 in active_teams:
        row_d = {"team": t1}
        for t2 in active_teams:
            if t1 == t2:
                row_d[t2] = None
                continue
            sub = dec_active[((dec_active["team1_key"] == t1) & (dec_active["team2_key"] == t2)) | ((dec_active["team1_key"] == t2) & (dec_active["team2_key"] == t1))]
            if len(sub) == 0:
                row_d[t2] = None
            else:
                row_d[t2] = round((sub["winner_key"] == t1).mean() * 100, 1)
        h2h_records.append(row_d)

    # 12: Super Over frequency and outcomes
    so_matches = matches[matches["super_over_occurred"]].copy()
    so_by_season = so_matches.groupby("season_year").size().to_dict()
    so_outcomes = so_matches["eliminator_raw"].value_counts().to_dict()

    # 14: Toss decision & outcome association (observational chi-square test)
    toss_df = decisive.copy()
    toss_df["toss_winner_won"] = (toss_df["toss_winner_raw"] == toss_df["winner_raw"]).astype(int)
    toss_overall_pct = round(float(toss_df["toss_winner_won"].mean() * 100), 2)
    ct = pd.crosstab(toss_df["toss_decision"], toss_df["toss_winner_won"])
    chi2, p_val, dof, _ = chi2_contingency(ct)
    toss_by_decision = (
        toss_df.groupby("toss_decision", as_index=False)
        .agg(matches=("match_id", "count"), toss_winner_wins=("toss_winner_won", "sum"))
    )
    toss_by_decision["win_pct"] = (toss_by_decision["toss_winner_wins"] / toss_by_decision["matches"] * 100).round(2)

    # ---------------- Generate Visualizations ----------------
    plt.style.use("seaborn-v0_8-whitegrid")

    # Fig 1: Overall Team Win %
    fig, ax = plt.subplots(figsize=(10, 5.5))
    plot_df = team_win_summary.sort_values("win_pct", ascending=True)
    colors = ["#1f77b4" if t in active_teams else "#999999" for t in plot_df["team_key"]]
    ax.barh(plot_df["team_key"], plot_df["win_pct"], color=colors)
    ax.axvline(50, color="#cc3333", linestyle="--", linewidth=1, label="50%")
    ax.set_xlabel("Decisive-Match Win Percentage (%)")
    ax.set_title("IPL Team Win Percentage (2008–2026, Active = Blue, Defunct/Temp = Gray)")
    for i, (pct, n) in enumerate(zip(plot_df["win_pct"], plot_df["decisive_matches"])):
        ax.text(pct + 0.5, i, f"{pct:.1f}% (n={n})", va="center", fontsize=8.5)
    ax.set_xlim(0, max(plot_df["win_pct"]) + 12)
    ax.legend()
    _save_fig(fig_dir / "team_win_percentage.png")

    # Fig 2: Season-wise Avg 1st-Innings Score
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot(season_scoring["season_year"], season_scoring["avg_inn1_score"], marker="o", linewidth=2, color="#0d6efd")
    ax.set_xticks(season_scoring["season_year"])
    ax.tick_params(axis="x", rotation=45)
    ax.set_ylabel("Average 1st-Innings Score (Runs)")
    ax.set_title("IPL Average 1st-Innings Score by Season (2008–2026)")
    for x, y in zip(season_scoring["season_year"], season_scoring["avg_inn1_score"]):
        ax.text(x, y + 1.5, f"{y:.0f}", ha="center", fontsize=7.5)
    _save_fig(fig_dir / "season_scoring_trend.png")

    # Fig 3: Phase-wise Scoring & Boundary %
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    labels = ["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"]
    axes[0].bar(labels, phase_summary["rpo"], color=["#2ca02c", "#1f77b4", "#d62728"])
    axes[0].set_ylabel("Runs Per Over (RPO)")
    axes[0].set_title("Scoring Rate by Innings Phase")
    for i, v in enumerate(phase_summary["rpo"]):
        axes[0].text(i, v + 0.15, f"{v:.2f}", ha="center", fontsize=9)
    axes[1].bar(labels, phase_summary["dot_pct"], color=["#2ca02c", "#1f77b4", "#d62728"], alpha=0.8)
    axes[1].set_ylabel("Dot-Ball Percentage (%)")
    axes[1].set_title("Dot-Ball % by Innings Phase")
    for i, v in enumerate(phase_summary["dot_pct"]):
        axes[1].text(i, v + 0.6, f"{v:.1f}%", ha="center", fontsize=9)
    _save_fig(fig_dir / "phase_performance.png")

    # Fig 4: Top Venues Avg 1st-Innings Score & Chase Win % (min 20 matches)
    top_venues = venue_summary[venue_summary["matches"] >= 20].sort_values("avg_inn1_score", ascending=True)
    fig, ax = plt.subplots(figsize=(10.5, 6))
    short_names = [v[:35] + ("..." if len(v) > 35 else "") for v in top_venues["venue_canonical"]]
    ax.barh(short_names, top_venues["avg_inn1_score"], color="#4e79a7")
    ax.set_xlabel("Average 1st-Innings Score")
    ax.set_title("Average 1st-Innings Score at Major IPL Venues (≥ 20 Matches)")
    for i, (sc, ch, n) in enumerate(zip(top_venues["avg_inn1_score"], top_venues["chase_win_pct"], top_venues["matches"])):
        ax.text(sc + 0.8, i, f"{sc:.1f} (chase {ch:.0f}%, n={n})", va="center", fontsize=7.5)
    ax.set_xlim(0, max(top_venues["avg_inn1_score"]) + 38)
    _save_fig(fig_dir / "venue_scoring_profile.png")

    # Fig 5: Active-10 Head-to-Head Win % Heatmap
    h2h_mat = pd.DataFrame(h2h_records).set_index("team")
    fig, ax = plt.subplots(figsize=(8.8, 7.2))
    data_arr = h2h_mat.to_numpy(dtype=float)
    im = ax.imshow(data_arr, cmap="RdYlGn", vmin=20, vmax=80)
    ax.set_xticks(range(len(active_teams)))
    ax.set_yticks(range(len(active_teams)))
    ax.set_xticklabels(active_teams, rotation=45, ha="right")
    ax.set_yticklabels(active_teams)
    for i in range(len(active_teams)):
        for j in range(len(active_teams)):
            val = data_arr[i, j]
            if not np.isnan(val):
                ax.text(j, i, f"{val:.0f}%", ha="center", va="center", fontsize=7.5)
    fig.colorbar(im, ax=ax, label="Row Team Win %")
    ax.set_title("Head-to-Head Win % Among Active 10 Franchises (2008–2026)")
    _save_fig(fig_dir / "h2h_heatmap.png")

    stats = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_matches": int(len(matches)),
        "decisive_normal_matches": int(len(decisive)),
        "team_win_summary": team_win_summary.to_dict(orient="records"),
        "historical_franchise_summary": hist_summary.to_dict(orient="records"),
        "team_batting_summary": team_bat_summary.to_dict(orient="records"),
        "team_bowling_summary": team_bowl_summary.to_dict(orient="records"),
        "top_batters": top_batters.to_dict(orient="records"),
        "top_bowlers": top_bowlers.to_dict(orient="records"),
        "phase_summary": phase_summary.to_dict(orient="records"),
        "season_scoring_trend": season_scoring.to_dict(orient="records"),
        "top_venues": venue_summary.head(15).to_dict(orient="records"),
        "super_overs": {
            "count": int(len(so_matches)),
            "by_season": {str(k): int(v) for k, v in sorted(so_by_season.items())},
            "eliminator_winners": {str(k): int(v) for k, v in so_outcomes.items()},
        },
        "toss_analysis": {
            "overall_toss_winner_win_pct": toss_overall_pct,
            "by_decision": toss_by_decision.to_dict(orient="records"),
            "chi2_statistic": round(float(chi2), 4),
            "p_value": round(float(p_val), 4),
            "degrees_of_freedom": int(dof),
        },
        "figures_generated": sorted(p.name for p in fig_dir.glob("*.png")),
    }
    (reports_dir / "eda_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def main() -> int:
    stats = run_eda(REPO_ROOT)
    print(f"EDA complete — {len(stats['figures_generated'])} figures saved to reports/figures/")
    print(f"Toss chi2={stats['toss_analysis']['chi2_statistic']}, p={stats['toss_analysis']['p_value']}, overall toss win%={stats['toss_analysis']['overall_toss_winner_win_pct']}%")
    print(f"Super Overs: {stats['super_overs']['count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
