"""Safe model adaptation controller with minimum sample constraints, audit log & rollback."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class AdaptationEvent:
    timestamp_utc: str
    action: str  # retain_baseline | propose_adaptation | adapt | rollback
    reason: str
    sample_size: int
    baseline_log_loss: float
    candidate_log_loss: float
    previous_model: str
    active_model: str


@dataclass
class AdaptationController:
    """Enforces safe governance: drift alerts never auto-replace the protected baseline."""

    baseline_model: str = "phase18_damped_elo"
    active_model: str = "phase18_damped_elo"
    min_sample_size: int = 100
    min_ll_improvement: float = 0.003
    history: list[AdaptationEvent] = field(default_factory=list)

    def evaluate_candidate(
        self,
        candidate_name: str,
        sample_size: int,
        baseline_ll: float,
        candidate_ll: float,
        significant_95: bool,
    ) -> dict[str, Any]:
        prev = self.active_model
        gain = baseline_ll - candidate_ll
        if sample_size < self.min_sample_size:
            action = "retain_baseline"
            reason = f"Insufficient samples ({sample_size} < {self.min_sample_size})."
        elif not significant_95:
            action = "retain_baseline"
            reason = "Paired 95% CI crosses zero; improvement not statistically significant."
        elif gain < self.min_ll_improvement:
            action = "retain_baseline"
            reason = f"Improvement ({gain:.5f}) below required safety margin ({self.min_ll_improvement:.5f})."
        else:
            action = "adapt"
            self.active_model = candidate_name
            reason = f"Verified OOF gain ({gain:.5f}) with statistical significance and adequate sample."

        ev = AdaptationEvent(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            action=action,
            reason=reason,
            sample_size=sample_size,
            baseline_log_loss=round(baseline_ll, 5),
            candidate_log_loss=round(candidate_ll, 5),
            previous_model=prev,
            active_model=self.active_model,
        )
        self.history.append(ev)
        return asdict(ev)

    def rollback(self, reason: str = "Manual safety rollback to protected baseline.") -> dict[str, Any]:
        prev = self.active_model
        self.active_model = self.baseline_model
        ev = AdaptationEvent(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            action="rollback",
            reason=reason,
            sample_size=0,
            baseline_log_loss=0.0,
            candidate_log_loss=0.0,
            previous_model=prev,
            active_model=self.active_model,
        )
        self.history.append(ev)
        return asdict(ev)
