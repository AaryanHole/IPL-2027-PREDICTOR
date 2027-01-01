"""End-to-end delivery & scorecard synchronization engine integrated with Phase 10 probability."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.match_intelligence.delivery_processor import apply_delivery
from src.match_intelligence.match_probability import DynamicWinProbabilityEngine
from src.match_intelligence.match_state import MatchState
from src.match_intelligence.providers.base_provider import NormalizedDelivery, NormalizedScorecard
from src.match_intelligence.synchronization.event_deduplication import EventDeduplicator
from src.match_intelligence.synchronization.match_state_recovery import MatchStateStore
from src.match_intelligence.synchronization.missing_delivery_detection import detect_missing_sequences
from src.match_intelligence.synchronization.score_reconciliation import reconcile_scorecard
from src.match_intelligence.synchronization.synchronization_monitor import SyncMonitor


class DeliverySynchronizer:
    """Synchronizes either delivery-level or scorecard-only updates without fabricating events."""

    def __init__(
        self,
        match_id: str,
        team1: str,
        team2: str,
        prob_engine: DynamicWinProbabilityEngine | None = None,
        store: MatchStateStore | None = None,
    ) -> None:
        self.match_id = str(match_id)
        self.state = MatchState(
            match_id=self.match_id,
            season_year=datetime.now(timezone.utc).year,
            date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            team1=team1,
            team2=team2,
        )
        self.dedup = EventDeduplicator()
        self.monitor = SyncMonitor(match_id=self.match_id)
        self.prob_engine = prob_engine or DynamicWinProbabilityEngine()
        self.store = store
        self.observed_sequences: list[int] = []
        self.probability_history: list[dict[str, Any]] = []
        self.latest_scorecard: dict[str, Any] | None = None
        self.last_reconciliation: dict[str, Any] = {"reconciled": True, "scorecard_available": False, "discrepancies": []}

    def _append_prob_snapshot(
        self,
        source: str,
        data_mode: str,
        batting_team: str,
        innings_number: int,
        runs: int,
        wickets_remaining: int,
        balls_remaining: int,
        target: int | None,
        provider_timestamp: str | None,
    ) -> dict[str, Any]:
        p1 = self.prob_engine.predict_team1_prob(
            team1=self.state.team1,
            batting_team=batting_team,
            innings_number=innings_number,
            runs=runs,
            wickets_remaining=wickets_remaining,
            balls_remaining=balls_remaining,
            target=target,
        )
        snap = {
            "seq": len(self.probability_history) + 1,
            "innings_number": innings_number,
            "runs": runs,
            "wickets_remaining": wickets_remaining,
            "balls_remaining": balls_remaining,
            "target": target,
            "win_prob_team1": p1,
            "win_prob_team2": round(1.0 - p1, 4),
            "source": source,
            "data_mode": data_mode,
            "model_name": self.prob_engine.model_name,
            "provider_timestamp": provider_timestamp,
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
        }
        # Only append if state changed from last snapshot
        if self.probability_history:
            prev = self.probability_history[-1]
            if (
                prev["innings_number"] == snap["innings_number"]
                and prev["runs"] == snap["runs"]
                and prev["wickets_remaining"] == snap["wickets_remaining"]
                and prev["balls_remaining"] == snap["balls_remaining"]
            ):
                return prev
        self.probability_history.append(snap)
        return snap

    def ingest_deliveries(self, deliveries: list[NormalizedDelivery]) -> dict[str, Any]:
        fresh = self.dedup.filter_new(deliveries)
        applied_count = 0
        for d in fresh:
            row = d.to_dict()
            _, applied = apply_delivery(self.state, row)
            if not applied:
                continue
            applied_count += 1
            self.observed_sequences.append(d.sequence_id)
            inn = self.state.current_innings
            if inn is not None:
                self._append_prob_snapshot(
                    source=d.provider,
                    data_mode=d.data_mode,
                    batting_team=inn.batting_team,
                    innings_number=inn.innings_number,
                    runs=inn.runs,
                    wickets_remaining=inn.wickets_remaining,
                    balls_remaining=inn.balls_remaining,
                    target=inn.target,
                    provider_timestamp=d.provider_timestamp,
                )

        gaps = detect_missing_sequences(self.observed_sequences)
        self.monitor.accepted_deliveries += applied_count
        self.monitor.duplicates_skipped = self.dedup.duplicates_skipped
        self.monitor.missing_sequences_count = gaps["missing_count"]
        if deliveries:
            self.monitor.mark_sync(deliveries[0].data_mode)
        if self.store is not None:
            self.store.save(self.match_id, self.snapshot())
        return {
            "applied_deliveries": applied_count,
            "duplicates_skipped": self.dedup.duplicates_skipped,
            "gaps": gaps,
        }

    def ingest_scorecard_only(self, scorecard: NormalizedScorecard) -> dict[str, Any]:
        """Update periodic scorecard analytics & probability without fabricating deliveries."""
        self.latest_scorecard = scorecard.to_dict()
        self.monitor.scorecard_updates += 1
        self.monitor.mark_sync(scorecard.data_mode)

        inn = self.state.current_innings
        if inn is not None:
            self.last_reconciliation = reconcile_scorecard(
                reconstructed_runs=inn.runs,
                reconstructed_wickets=inn.wickets,
                reconstructed_legal_balls=inn.legal_balls,
                scorecard=scorecard,
            )
            self.monitor.reconciliation_ok = bool(self.last_reconciliation["reconciled"])
        else:
            self.last_reconciliation = {
                "reconciled": True,
                "scorecard_available": True,
                "discrepancies": [],
                "authoritative_score": f"{scorecard.runs}/{scorecard.wickets} ({scorecard.overs})",
            }

        snap = self._append_prob_snapshot(
            source=scorecard.provider,
            data_mode=scorecard.data_mode,
            batting_team=scorecard.batting_team,
            innings_number=scorecard.innings_number,
            runs=scorecard.runs,
            wickets_remaining=max(0, 10 - scorecard.wickets),
            balls_remaining=max(0, 120 - scorecard.legal_balls),
            target=scorecard.target,
            provider_timestamp=scorecard.provider_timestamp,
        )
        if self.store is not None:
            self.store.save(self.match_id, self.snapshot())
        return {
            "scorecard_updated": True,
            "reconciliation": self.last_reconciliation,
            "latest_probability": snap,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "match_id": self.match_id,
            "state": self.state.snapshot(),
            "latest_scorecard": self.latest_scorecard,
            "probability_history": self.probability_history,
            "reconciliation": self.last_reconciliation,
            "sync_monitor": self.monitor.to_dict(),
        }
