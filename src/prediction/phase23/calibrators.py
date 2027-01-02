"""Lightweight, locally executable post-hoc probability calibrators."""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from src.prediction.phase20.evaluation_protocol import DEFAULT_SEED, clip_probs


def _logit(p: np.ndarray) -> np.ndarray:
    cp = clip_probs(p)
    return np.log(cp / (1.0 - cp))


def _sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(z, -20.0, 20.0)))


def fit_predict_platt(
    train_probs: np.ndarray,
    train_y: np.ndarray,
    test_probs: np.ndarray,
    c_val: float = 1.0,
) -> np.ndarray:
    """Platt scaling in logit space fitted strictly on past training predictions."""
    x_tr = _logit(train_probs).reshape(-1, 1)
    y_tr = np.asarray(train_y, dtype=int)
    x_te = _logit(test_probs).reshape(-1, 1)
    if len(y_tr) < 10 or len(np.unique(y_tr)) < 2:
        return clip_probs(test_probs)
    clf = LogisticRegression(C=c_val, max_iter=500, random_state=DEFAULT_SEED)
    clf.fit(x_tr, y_tr)
    return clip_probs(clf.predict_proba(x_te)[:, 1])


def fit_predict_temperature(
    train_probs: np.ndarray,
    train_y: np.ndarray,
    test_probs: np.ndarray,
) -> tuple[np.ndarray, float]:
    """1-parameter temperature scaling (`logit(p) / T`).

    Guaranteed to preserve exact team-order symmetry (`P(t1,t2) + P(t2,t1) == 1`).
    """
    z_tr = _logit(train_probs)
    y_tr = np.asarray(train_y, dtype=float)
    z_te = _logit(test_probs)
    if len(y_tr) < 10:
        return clip_probs(test_probs), 1.0

    def nll(temp: float) -> float:
        p = clip_probs(_sigmoid(z_tr / temp))
        return float(-np.mean(y_tr * np.log(p) + (1.0 - y_tr) * np.log(1.0 - p)))

    res = minimize_scalar(nll, bounds=(0.25, 25.0), method="bounded")
    t_opt = float(res.x) if res.success else 1.0
    return clip_probs(_sigmoid(z_te / t_opt)), round(t_opt, 4)


def fit_predict_isotonic(
    train_probs: np.ndarray,
    train_y: np.ndarray,
    test_probs: np.ndarray,
) -> np.ndarray:
    """Non-parametric Isotonic Regression fitted strictly on past predictions."""
    p_tr = clip_probs(train_probs)
    y_tr = np.asarray(train_y, dtype=float)
    p_te = clip_probs(test_probs)
    if len(y_tr) < 20:
        return p_te
    iso = IsotonicRegression(y_min=0.01, y_max=0.99, out_of_bounds="clip")
    iso.fit(p_tr, y_tr)
    return clip_probs(iso.predict(p_te))


def fit_predict_beta(
    train_probs: np.ndarray,
    train_y: np.ndarray,
    test_probs: np.ndarray,
    c_val: float = 1.0,
) -> np.ndarray:
    """Beta calibration using `[log(p), -log(1-p)]` in regularized logistic regression."""
    p_tr = clip_probs(train_probs)
    p_te = clip_probs(test_probs)
    y_tr = np.asarray(train_y, dtype=int)
    if len(y_tr) < 15 or len(np.unique(y_tr)) < 2:
        return p_te
    x_tr = np.column_stack([np.log(p_tr), -np.log(1.0 - p_tr)])
    x_te = np.column_stack([np.log(p_te), -np.log(1.0 - p_te)])
    clf = LogisticRegression(C=c_val, max_iter=500, random_state=DEFAULT_SEED)
    clf.fit(x_tr, y_tr)
    return clip_probs(clf.predict_proba(x_te)[:, 1])
