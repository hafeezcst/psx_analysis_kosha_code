"""Institutional fund holdings data for PSX-listed stocks.

This module provides the infrastructure for tracking which mutual funds,
ETFs, and institutional investors hold the stocks in the analysis universe.

Data sources that could populate this (none are currently integrated):
- MUFAP (Mutual Funds Association of Pakistan) monthly fund reports
- SECP (Securities and Exchange Commission of Pakistan) filings
- PSX institutional disclosure filings
- Commercial fund-database APIs (e.g., Bloomberg, Refinitiv)

Without an external data source, fund holdings data must be provided manually
in data/fund_holdings.tsv with columns: FUND_NAME, FUND_MANAGER, FUND_TYPE,
TICKER, HOLDING_PCT, AUM_M_PKR.
"""

import csv
import logging
import os

logger = logging.getLogger(__name__)

FUND_HOLDINGS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "fund_holdings.tsv",
)


def load_fund_holdings(path: str = None) -> dict:
    """Load fund holdings data from a TSV file.

    Returns a dict mapping ticker -> list of fund holding dicts, where each
    dict has keys: fund_name, fund_manager, fund_type, holding_pct, aum_m_pkr.

    If the file does not exist or cannot be read, returns an empty dict.
    """
    path = path or FUND_HOLDINGS_FILE
    if not os.path.exists(path):
        logger.info("No fund holdings file found at %s. Fund manager data unavailable.", path)
        return {}

    holdings = {}
    try:
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                ticker = (row.get("TICKER") or "").strip().upper()
                if not ticker:
                    continue
                if ticker not in holdings:
                    holdings[ticker] = []
                holdings[ticker].append({
                    "fund_name": (row.get("FUND_NAME") or "").strip(),
                    "fund_manager": (row.get("FUND_MANAGER") or "").strip(),
                    "fund_type": (row.get("FUND_TYPE") or "").strip(),
                    "holding_pct": _to_float(row.get("HOLDING_PCT")) or 0.0,
                    "aum_m_pkr": _to_float(row.get("AUM_M_PKR")) or 0.0,
                })
    except Exception as exc:
        logger.warning("Could not read fund holdings file %s: %s", path, exc)
        return {}

    if holdings:
        logger.info("Loaded fund holdings for %d tickers.", len(holdings))
    else:
        logger.info("Fund holdings file is empty.")
    return holdings


def annotate_with_fund_holdings(ranked: list, holdings: dict = None) -> list:
    """Add fund manager holding information to each ranked stock record.

    Each record gets a new key 'fund_holdings' which is a list of dicts
    (possibly empty) with fund_name, fund_manager, fund_type, holding_pct,
    and aum_m_pkr.
    """
    if holdings is None:
        holdings = load_fund_holdings()

    if not holdings:
        # No fund data available; add empty list to each record for consistency.
        for record in ranked:
            record["fund_holdings"] = []
        return ranked

    annotated_count = 0
    for record in ranked:
        ticker = record.get("ticker", "").upper()
        record["fund_holdings"] = holdings.get(ticker, [])
        if record["fund_holdings"]:
            annotated_count += 1

    if annotated_count:
        logger.info("Annotated %d of %d stocks with fund holdings data.", annotated_count, len(ranked))
    else:
        logger.info("No fund holdings data matched any of the %d ranked stocks.", len(ranked))

    return ranked


def _to_float(text):
    """Parse a numeric string to float, or return None."""
    if text is None:
        return None
    cleaned = str(text).replace(",", "").replace("%", "").strip()
    if not cleaned or cleaned in ("-", "--", "N/A"):
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None