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
    KMI30_TICKERS,
    MIN_RETURN_PCT,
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


def _estimate_return(record: dict) -> float:
    """Estimate expected return percentage for a stock.

    Uses a simple model: earnings yield (1/PE) + dividend yield.
    This gives a rough total-return expectation without needing forward growth data.
    """
    pe = record.get("pe", 99.0)
    div_yield = record.get("dividend_yield", 0.0)
    earnings_yield = (1.0 / pe * 100.0) if pe > 0 else 0.0
    return round(earnings_yield + div_yield, 2)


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

    ticker = record.get("ticker", "")
    index_membership = "KMI30" if ticker in KMI30_TICKERS else "KMI100-only"
    est_return = _estimate_return(record)

    out = dict(record)
    out["score_pe"] = round(s_pe, 4)
    out["score_peg"] = round(s_peg, 4)
    out["score_roe"] = round(s_roe, 4)
    out["score_debt"] = round(s_debt, 4)
    out["composite_score"] = round(composite, 4)
    out["index_membership"] = index_membership
    out["est_return_pct"] = est_return
    return out


def rank_stocks(records: list, top_n: int = 30, min_return: float = None) -> list:
    """Score every record and return the top-N sorted by composite score (desc).

    By default only the top 30 stocks are returned (the initial Islamic
    screening scope). Pass top_n=100 to expand the result to the full
    KSE 100 universe.

    If min_return is provided, only stocks with an estimated return >= min_return
    are included in the ranking.
    """
    scored = [score_stock(r) for r in records]

    if min_return is not None:
        before = len(scored)
        scored = [r for r in scored if r["est_return_pct"] >= min_return]
        logger.info(
            "Return filter (>= %.1f%%): %d of %d stocks passed.",
            min_return, len(scored), before,
        )

    scored.sort(key=lambda r: r["composite_score"], reverse=True)
    for i, r in enumerate(scored, 1):
        r["rank"] = i
    result = scored[:top_n]
    logger.info("Ranked %d stocks (showing top %d).", len(scored), len(result))
    return result
