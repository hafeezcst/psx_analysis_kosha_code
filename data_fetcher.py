"""Fetch PSX stock data.

Tries to pull the stock list and per-stock fundamentals from the configured
data source (PSX website or a market-data API). If the network is unavailable
or the source changes, it falls back to a small sample dataset so the rest of
the pipeline (analyzer, main) can still be exercised.
"""

from __future__ import annotations

import logging

import pandas as pd
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Columns the analyzer expects.
COLUMNS = [
    "ticker",
    "name",
    "price",
    "pe",
    "pb",
    "dividend_yield",
    "eps",
    "revenue_growth",
    "net_margin",
    "momentum",
]

# Minimal sample used when no live data can be fetched.
_SAMPLE_ROWS = [
    {"ticker": "OGDC", "name": "Oil & Gas Development Co", "price": 210.5,
     "pe": 8.2, "pb": 1.1, "dividend_yield": 6.5, "eps": 25.7,
     "revenue_growth": 0.04, "net_margin": 0.22, "momentum": 0.05},
    {"ticker": "HUBC", "name": "Hub Power Company", "price": 145.0,
     "pe": 6.9, "pb": 0.9, "dividend_yield": 7.8, "eps": 21.0,
     "revenue_growth": 0.02, "net_margin": 0.18, "momentum": -0.02},
    {"ticker": "MEBL", "name": "Meehan Bank", "price": 235.0,
     "pe": 12.4, "pb": 1.6, "dividend_yield": 3.1, "eps": 18.9,
     "revenue_growth": 0.09, "net_margin": 0.15, "momentum": 0.11},
    {"ticker": "PSBC", "name": "Pakistan State Bank", "price": 118.0,
     "pe": 9.8, "pb": 1.3, "dividend_yield": 4.4, "eps": 12.0,
     "revenue_growth": 0.06, "net_margin": 0.12, "momentum": 0.03},
]


def _headers(config: dict) -> dict:
    return {"User-Agent": config.get("data", {}).get("user_agent", "psx-analysis/1.0")}


def _parse_stock_table(html: str) -> pd.DataFrame:
    """Parse a stock table out of an HTML page.

    The PSX site layout changes over time, so this is best-effort: it looks
    for the first table whose header row contains a price-like column.
    """
    soup = BeautifulSoup(html, "html.parser")
    for table in soup.find_all("table"):
        header = [th.get_text(strip=True).lower() for th in table.find_all("th")]
        if not any("price" in h or "last" in h for h in header):
            continue
        rows = []
        for tr in table.find_all("tr")[1:]:
            cells = [td.get_text(strip=True) for td in tr.find_all("td")]
            if len(cells) < 2:
                continue
            rows.append(cells)
        if rows:
            df = pd.DataFrame(rows, columns=header)
            return df
    return pd.DataFrame()


def _to_float(value) -> float:
    try:
        return float(str(value).replace(",", "").replace("Rs", "").strip())
    except (TypeError, ValueError):
        return float("nan")


def fetch_stock_list(config: dict) -> pd.DataFrame:
    """Return a DataFrame of PSX stocks with the columns in COLUMNS."""
    data_cfg = config.get("data", {})
    api_url = data_cfg.get("api_url") or ""
    base_url = data_cfg.get("base_url", "")
    timeout = data_cfg.get("timeout", 15)
    tickers = config.get("tickers") or []

    # 1) Prefer a JSON API if one is configured.
    if api_url:
        try:
            resp = requests.get(api_url, headers=_headers(config), timeout=timeout)
            resp.raise_for_status()
            payload = resp.json()
            records = payload if isinstance(payload, list) else payload.get("data", [])
            df = pd.DataFrame(records)
            if not df.empty:
                return _normalise(df, tickers)
        except Exception as exc:  # noqa: BLE001 - fall through to scraping
            logger.warning("API fetch failed: %s", exc)

    # 2) Otherwise scrape the stock-list page.
    if base_url:
        try:
            resp = requests.get(base_url, headers=_headers(config), timeout=timeout)
            resp.raise_for_status()
            df = _parse_stock_table(resp.text)
            if not df.empty:
                return _normalise(df, tickers)
        except Exception as exc:  # noqa: BLE001 - fall through to sample
            logger.warning("Scrape failed: %s", exc)

    # 3) Offline fallback so the pipeline still runs.
    logger.warning("Using sample dataset (no live data available).")
    df = pd.DataFrame(_SAMPLE_ROWS)
    return _normalise(df, tickers)


def _normalise(df: pd.DataFrame, tickers: list) -> pd.DataFrame:
    """Coerce to COLUMNS and optionally filter to the configured tickers."""
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    # Map common header names onto our canonical columns.
    rename = {
        "symbol": "ticker",
        "stock": "ticker",
        "company": "name",
        "company_name": "name",
        "last_price": "price",
        "close": "price",
        "p_e": "pe",
        "price_earnings": "pe",
        "p_b": "pb",
        "price_book": "pb",
    }
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})

    for col in COLUMNS:
        if col not in df.columns:
            df[col] = float("nan")

    df = df[COLUMNS]

    if tickers:
        wanted = {t.upper() for t in tickers}
        df = df[df["ticker"].astype(str).str.upper().isin(wanted)]

    return df.reset_index(drop=True)
