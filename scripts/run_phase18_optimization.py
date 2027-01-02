"""Run Phase 18 chronological optimization, ablation & calibration study."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.prediction.phase18.optimization import run_phase18_optimization


def main() -> None:
    res = run_phase18_optimization()
    out = REPO_ROOT / "reports" / "phase18_validation.json"
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print("Phase 18 Chronological Model Comparison:")
    for name, m in res["models"].items():
        o = m["oof_2022_2025"]
        h = m["holdout_2026"]
        print(
            f"  {name:30s} | OOF LL={o['log_loss']:.5f} AUC={o['roc_auc']:.4f} ECE={o['ece']:.4f} "
            f"| 2026 LL={h['log_loss']:.5f} AUC={h['roc_auc']:.4f}"
        )
    print(f"Best OOF LogLoss: {res['best_by_oof_log_loss']} (gain vs elo={res['oof_improvement_over_elo_ll']:.5f})")
    print(f"Recommendation: {res['recommendation']}")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
