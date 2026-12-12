"""Compute analysis metrics and a weighted score for PSX stocks."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Lower is better for these (cheaper valuation).
LOWER_IS_BETTER = {"pe", "pb"}
# Higher is better for these.
HIGHER_IS_BETTER = {"dividend_yield", "momentum", "net_margin"}


def _normalise(series: pd.Series, lower_is_better: bool) -> pd.Series:
    """Min-max normalise a column to [0, 1].

    For lower-is-better metrics the scale is flipped so that a higher value
    always means "better". NaN stays NaN.
    """
    s = pd.to_numeric(series, errors="coerce")
    lo, hi = s.min(), s.max()
    if not np.isfinite(lo) or not np.isfinite(hi) or hi == lo:
        return pd.Series(0.5, index=s.index)
    norm = (s - lo) / (hi - lo)
    return (1 - norm) if lower_is_better else norm


def compute_scores(df: pd.DataFrame, weights: dict) -> pd.DataFrame:
    """Add a 'score' column using the configured weights.

    Each metric is normalised to [0, 1] across the universe, then combined
    with the weights. Metrics missing from the data are skipped and the
    remaining weights are re-normalised.
    """
    df = df.copy()
    df["score"] = 0.0
    active_weight = 0.0

    for metric, weight in weights.items():
        if weight <= 0 or metric not in df.columns:
            continue
        lower = metric in LOWER_IS_BETTER
        higher = metric in HIGHER_IS_BETTER
        if not lower and not higher:
            # Treat unknown metrics as higher-is-better by default.
            lower = False
        norm = _normalise(df[metric], lower)
        df["score"] += weight * norm.fillna(0.5)
        active_weight += weight

    if active_weight > 0:
        df["score"] = df["score"] / active_weight

    return df


def rank(df: pd.DataFrame, top_n: int | None = None) -> pd.DataFrame:
    """Sort by score (best first) and add a 'rank' column."""
    df = df.sort_values("score", ascending=False).reset_index(drop=True)
    df.insert(0, "rank", df.index + 1)
    if top_n is not None and top_n > 0:
        df = df.head(top_n)
    return df
