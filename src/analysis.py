"""Compute composite scores and rank PSX stocks."""

import logging

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import (
    MAX_PE_RATIO,
    MAX_PEG_RATIO,
    MAX_DEBT_TO_EQUITY,
    WEIGHTS,
)

logger = logging.getLogger(__name__)


def _score_pe(pe: float) -> float:
    """Score PE: 0.0 when PE <= 0, 1.0 when value <= 10, 0.0 when value >= MAX_PE_RATIO."""
    if pe <= 0:
        return 0.0
    if pe <= 10:
        return 1.0
    if pe >= MAX_PE_RATIO:
        return 0.0
    return (MAX_PE_RATIO - pe) / (MAX_PE_RATIO - 10)


def _score_peg(peg: float) -> float:
    """Score PEG: 1.0 when PEG <= 0, 0.0 when PEG >= MAX_PEG_RATIO."""
    if peg <= 0:
        return 1.0
    if peg >= MAX_PEG_RATIO:
        return 0.0
    return (MAX_PEG_RATIO - peg) / MAX_PEG_RATIO


def _score_roe(roe: float) -> float:
    """Score ROE: 1.0 when ROE >= 30%, 0.0 when ROE <= 0%."""
    if roe <= 0:
        return 0.0
    if roe >= 30:
        return 1.0
    return roe / 30.0


def _score_debt(debt_to_equity: float) -> float:
    """Score debt: 1.0 when D/E <= 0.2, 0.0 when D/E >= MAX_DEBT_TO_EQUITY."""
    if debt_to_equity < 0:
        return 0.0
    if debt_to_equity <= 0.2:
        return 1.0
    if debt_to_equity >= MAX_DEBT_TO_EQUITY:
        return 0.0
    return (MAX_DEBT_TO_EQUITY - debt_to_equity) / (MAX_DEBT_TO_EQUITY - 0.2)


MIN_MEASURES = 2   # a score from fewer measures than this says too little to rank a stock


def score_stock(record: dict) -> dict:
    """Return the record with a score per measure and a composite score.

    A measure without a figure gets no score (None) and is left out: the
    composite is the weighted average of the measures that have one. A company
    making a loss has no meaningful P/E, so there P/E counts as 0. The composite
    is None when fewer than MIN_MEASURES have a figure.
    """
    loss = record.get("eps") is not None and record["eps"] <= 0

    def part(scorer, value):
        return None if value is None else scorer(value)

    scores = {
        "pe": 0.0 if loss else part(_score_pe, record["pe"]),
        "peg": part(_score_peg, record["peg"]),
        "roe": part(_score_roe, record["roe_pct"]),
        "debt": part(_score_debt, record["debt_to_equity"]),
    }
    known = {k: v for k, v in scores.items() if v is not None}

    out = dict(record)
    for k, v in scores.items():
        out["score_" + k] = None if v is None else round(v, 4)
    out["measures"] = len(known)
    # Expected return based on earnings growth rate; None when the source has no growth figure
    growth = record.get("growth_pct")
    out["expected_return"] = None if growth is None else round(growth, 2)
    out["composite_score"] = None
    if len(known) >= MIN_MEASURES:
        total = sum(WEIGHTS[k] * v for k, v in known.items())
        out["composite_score"] = round(total / sum(WEIGHTS[k] for k in known), 4)
    return out


def rank_stocks(records: list, top_n: int = None, min_return: float = None) -> list:
    """Score every record and return them best first; top_n keeps only the first ones.

    Stocks with too few figures for a score are left out. With min_return, so are
    stocks whose expected return is lower or not known.
    """
    scored = [score_stock(r) for r in records]
    ranked = [r for r in scored if r["composite_score"] is not None]
    skipped = [r["ticker"] for r in scored if r["composite_score"] is None]
    if skipped:
        logger.warning("Too few figures to rank: %s.", ", ".join(skipped))
    if min_return is not None:
        unknown = sum(r["expected_return"] is None for r in ranked)
        ranked = [r for r in ranked if r["expected_return"] is not None and r["expected_return"] >= min_return]
        logger.info("%d stocks have an expected return >= %.1f%%.", len(ranked), min_return)
        if unknown:
            logger.warning("%d stocks have no growth figure, so --min-return leaves them out.", unknown)
    ranked.sort(key=lambda r: r["composite_score"], reverse=True)
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    logger.info("Ranked %d stocks.", len(ranked))
    return ranked[:top_n]
