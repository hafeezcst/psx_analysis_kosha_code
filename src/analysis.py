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
    MIN_RETURN_PCT,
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
    if debt_to_equity <= 0.2:
        return 1.0
    if debt_to_equity >= MAX_DEBT_TO_EQUITY:
        return 0.0
    return (MAX_DEBT_TO_EQUITY - debt_to_equity) / (MAX_DEBT_TO_EQUITY - 0.2)


def _score_return(expected_return_pct: float) -> float:
    """Score expected return: 1.0 when >= 2*MIN_RETURN_PCT, 0.0 when <= 0%."""
    if expected_return_pct <= 0:
        return 0.0
    if expected_return_pct >= 2 * MIN_RETURN_PCT:
        return 1.0
    return expected_return_pct / (2 * MIN_RETURN_PCT)


def score_stock(record: dict) -> dict:
    """Return the record augmented with per-metric scores and a composite score."""
    s_pe = _score_pe(record["pe"])
    s_peg = _score_peg(record["peg"])
    s_roe = _score_roe(record["roe_pct"])
    s_debt = _score_debt(record["debt_to_equity"])

    # Expected annual return: earnings yield (1/PE) + dividend yield
    earnings_yield = (1.0 / record["pe"] * 100.0) if record["pe"] > 0 else 0.0
    dividend_yield = record.get("dividend_yield_pct", 0.0)
    expected_return_pct = round(earnings_yield + dividend_yield, 2)
    s_return = _score_return(expected_return_pct)

    composite = (
        WEIGHTS["pe"] * s_pe
        + WEIGHTS["peg"] * s_peg
        + WEIGHTS["roe"] * s_roe
        + WEIGHTS["debt"] * s_debt
        + WEIGHTS["return"] * s_return
    )

    out = dict(record)
    out["score_pe"] = round(s_pe, 4)
    out["score_peg"] = round(s_peg, 4)
    out["score_roe"] = round(s_roe, 4)
    out["score_debt"] = round(s_debt, 4)
    out["score_return"] = round(s_return, 4)
    out["expected_return_pct"] = expected_return_pct
    out["composite_score"] = round(composite, 4)
    return out


def rank_stocks(records: list, top_n: int = 30, min_return: float = None) -> list:
    """Score every record and return the top-N sorted by composite score (desc).

    By default only the top 30 stocks are returned (the initial Islamic
    screening scope). Pass top_n=100 to expand the result to the full
    KSE 100 universe. Stocks with expected return below min_return are
    filtered out before ranking.
    """
    scored = [score_stock(r) for r in records]
    scored.sort(key=lambda r: r["composite_score"], reverse=True)
    
    # Filter stocks that don't meet minimum return threshold
    if min_return is not None:
        scored = [r for r in scored if r.get("expected_return_pct", 0) >= min_return]
    
    for i, r in enumerate(scored, 1):
        r["rank"] = i
    result = scored[:top_n]
    logger.info("Ranked %d stocks (showing top %d).", len(scored), len(result))
    return result
