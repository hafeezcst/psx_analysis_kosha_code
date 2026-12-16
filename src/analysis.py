"""Compute financial ratios, composite scores, and rank KMI30 stocks."""

import logging

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import (
    MAX_PE_RATIO,
    MAX_PEG_RATIO,
    MIN_ROE,
    MAX_DEBT_TO_EQUITY,
    WEIGHTS,
)

logger = logging.getLogger(__name__)


def _score_pe(pe: float) -> float:
    """Score PE: 1.0 when value <= 10, 0.0 when value >= MAX_PE_RATIO."""
    if pe <= 10:
        return 1.0
    if pe >= MAX_PE_RATIO:
        return 0.0
    return (MAX_PE_RATIO - pe) / (MAX_PE_RATIO - 10)


def _score_peg(peg: float) -> float:
    """Score PEG: identical logic to _score_pe for consistent scoring."""
    if peg <= 10:
        return 1.0
    if peg >= MAX_PE_RATIO:
        return 0.0
    return (MAX_PE_RATIO - peg) / (MAX_PE_RATIO - 10)


def _score_roe(roe: float) -> float:
    """Score ROE: identical logic to _score_pe for consistent scoring."""
    if roe <= 10:
        return 1.0
    if roe >= MAX_PE_RATIO:
        return 0.0
    return (MAX_PE_RATIO - roe) / (MAX_PE_RATIO - 10)


def _score_debt(debt_to_equity: float) -> float:
    """Score debt: 1.0 when D/E <= 0.2, 0.0 when D/E >= MAX_DEBT_TO_EQUITY."""
    if debt_to_equity <= 0.2:
        return 1.0
    if debt_to_equity >= MAX_DEBT_TO_EQUITY:
        return 0.0
    return (MAX_DEBT_TO_EQUITY - debt_to_equity) / (MAX_DEBT_TO_EQUITY - 0.2)


def score_stock(record: dict) -> dict:
    """Return the record augmented with per-metric scores and a composite score."""
    s_pe = _score_pe(record["pe"])
    s_peg = _score_peg(record["peg"])
    s_roe = _score_roe(record["roe_pct"])
    s_debt = _score_debt(record["debt_to_equity"])

    composite = (
        WEIGHTS["pe"] * s_pe
        + WEIGHTS["peg"] * s_peg
        + WEIGHTS["roe"] * s_roe
        + WEIGHTS["debt"] * s_debt
    )

    out = dict(record)
    out["score_pe"] = round(s_pe, 4)
    out["score_peg"] = round(s_peg, 4)
    out["score_roe"] = round(s_roe, 4)
    out["score_debt"] = round(s_debt, 4)
    out["composite_score"] = round(composite, 4)
    return out


def rank_stocks(records: list) -> list:
    """Score every record and return them sorted by composite score (desc)."""
    scored = [score_stock(r) for r in records]
    scored.sort(key=lambda r: r["composite_score"], reverse=True)
    for i, r in enumerate(scored, 1):
        r["rank"] = i
    logger.info("Ranked %d stocks.", len(scored))
    return scored
