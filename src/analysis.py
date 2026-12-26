"""Compute financial ratios, composite scores, and rank KMI30 stocks."""

import logging

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import (
    MAX_PE_RATIO,
    MAX_PEG_RATIO,
    MAX_DEBT_TO_EQUITY,
    WEIGHTS,
    PROJECTION_YEARS,
    MAX_RETURN_PE_THRESHOLD,
)
from src.data_fetcher import _cap_growth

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

    # Earnings growth rate (historical or implied from P/E compression)
    earnings_growth_rate = _cap_growth(record.get("growth_pct", 0.0))

    # Projected return over PROJECTION_YEARS years based on earnings growth
    # Formula: (1 + growth_rate/100) ^ years - 1
    growth_rate_decimal = earnings_growth_rate / 100.0
    base = 1 + growth_rate_decimal
    if base <= 0:
        projected_return = -100.0  # total loss if growth drops value to zero or below
    else:
        projected_return = (base ** PROJECTION_YEARS - 1) * 100.0

    # Maximum return based on PE expansion to MAX_RETURN_PE_THRESHOLD
    # If current PE is below threshold, assume PE can expand to threshold
    current_pe = record.get("pe", 0.0)
    if current_pe > 0 and current_pe < MAX_RETURN_PE_THRESHOLD:
        # Max return = (threshold_pe / current_pe - 1) * 100
        max_return_pct = ((MAX_RETURN_PE_THRESHOLD / current_pe) - 1) * 100.0
    else:
        max_return_pct = 0.0

    # Monthly appreciation rate (annualized growth converted to monthly)
    # Formula: (1 + growth_rate_decimal) ^ (1/12) - 1
    if base > 0:
        monthly_appreciation_pct = ((base ** (1.0 / 12.0)) - 1) * 100.0
    else:
        monthly_appreciation_pct = -100.0

    out = dict(record)
    out["score_pe"] = round(s_pe, 4)
    out["score_peg"] = round(s_peg, 4)
    out["score_roe"] = round(s_roe, 4)
    out["score_debt"] = round(s_debt, 4)
    out["composite_score"] = round(composite, 4)
    out["earnings_growth_rate"] = round(earnings_growth_rate, 2)
    out["projected_return"] = round(projected_return, 2)
    out["max_return_pct"] = round(max_return_pct, 2)
    out["monthly_appreciation_pct"] = round(monthly_appreciation_pct, 4)
    return out


def rank_stocks(records: list, top_n: int = 30, min_return: float = None) -> list:
    """Score every record and return the top-N sorted by composite score (desc).

    By default only the top 30 stocks are returned (the initial Islamic
    screening scope). Pass top_n=100 to expand the result to the full
    KSE 100 universe.

    If min_return is provided, only stocks with projected_return >= min_return
    are included in the ranking.
    """
    scored = [score_stock(r) for r in records]

    # Filter by minimum projected return if specified
    if min_return is not None:
        scored = [r for r in scored if r["projected_return"] >= min_return]
        logger.info("Filtered %d stocks with projected return >= %.1f%%", len(scored), min_return)

    scored.sort(key=lambda r: r["composite_score"], reverse=True)
    for i, r in enumerate(scored, 1):
        r["rank"] = i
    result = scored[:top_n]
    logger.info("Ranked %d stocks (showing top %d).", len(scored), len(result))
    return result
