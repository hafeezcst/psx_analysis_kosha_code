"""Fetch fundamental and price data for KMI30 constituents.

Tries the live KMI30 API first; if the network is unavailable (e.g. in a
sandbox) it falls back to deterministic offline sample data so the pipeline
still runs end-to-end.
"""

import hashlib
import logging
import random
import re
from html.parser import HTMLParser

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import (
    API_BASE_URL,
    API_TIMEOUT,
    KMI30_TICKERS,
    KMI30_REAL_SNAPSHOT,
    SCSTRADE_URL,
    SCSTRADE_HEADERS,
)

logger = logging.getLogger(__name__)


def _seeded_value(seed: str, lo: float, hi: float) -> float:
    """Deterministic pseudo-random float in [lo, hi] derived from a string seed."""
    digest = hashlib.sha256(seed.encode()).digest()
    frac = int.from_bytes(digest[:8], "big") / (2 ** 64)
    return lo + frac * (hi - lo)


def _offline_fundamentals(ticker: str) -> dict:
    """Generate deterministic sample fundamentals for a ticker."""
    rng = random.Random(ticker)
    price = round(rng.uniform(20, 400), 2)
    eps = round(rng.uniform(0.5, 12.0), 2)
    pe = round(price / eps, 2) if eps > 0 else 99.0
    growth = round(rng.uniform(-5, 40), 1)
    peg = round(pe / growth, 2) if growth > 0 else 99.0
    roe = round(rng.uniform(2, 35), 1)
    debt_to_equity = round(rng.uniform(0.1, 2.5), 2)
    market_cap = round(rng.uniform(500, 50000), 1)  # in millions TRY
    return {
        "ticker": ticker,
        "price": price,
        "eps": eps,
        "pe": pe,
        "growth_pct": growth,
        "peg": peg,
        "roe_pct": roe,
        "debt_to_equity": debt_to_equity,
        "market_cap_m": market_cap,
        "source": "offline_sample",
    }


class _TableParser(HTMLParser):
    """Collect the rows of the first <table> found in the page."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None
        elif tag in ("td", "th") and self._cell is not None:
            self._row.append("".join(self._cell).strip())
            self._cell = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def _to_float(text: str):
    """Parse a numeric cell ('1.234,56' / '1,234.56' / '12.5') to float, else None."""
    if text is None:
        return None
    cleaned = text.replace("\u00a0", " ").replace(" ", "").replace("%", "")
    if not cleaned or cleaned in ("-", "--", "N/A"):
        return None
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:
        parts = cleaned.split(",")
        if len(parts[-1]) == 3 and len(parts) > 1:
            cleaned = cleaned.replace(",", "")
        else:
            cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _fetch_real_snapshot() -> list:
    """Build records from the real KMI 30 snapshot (SCSTRade valuation table).

    The snapshot carries Price, EPS Annual, P/E and ROE for every real
    constituent. PEG and D/E are not on that page, so they are set to
    neutral values (99.0 / 0.0) rather than invented.
    """
    records = []
    for ticker in KMI30_TICKERS:
        row = KMI30_REAL_SNAPSHOT.get(ticker)
        if row is None:
            continue
        records.append({
            "ticker": ticker,
            "price": row["price"],
            "eps": row["eps"],
            "pe": row["pe"] if row["pe"] else 99.0,
            "growth_pct": 0.0,
            "peg": 99.0,
            "roe_pct": row["roe"],
            "debt_to_equity": 0.0,
            "market_cap_m": 0.0,
            "source": "real_snapshot",
        })
    if not records:
        raise ValueError("no tickers found in the real KMI 30 snapshot")
    return records


def _fetch_scstrade() -> list:
    """Fetch the KMI30 valuation table from the SCSTRade market statistics page.

    Returns a list of fundamental dicts (one per table row). Raises on any
    network or parsing problem so the caller can fall back to offline data.
    """
    resp = requests.get(
        SCSTRADE_URL, headers=SCSTRADE_HEADERS, timeout=API_TIMEOUT
    )
    resp.raise_for_status()

    parser = _TableParser()
    parser.feed(resp.text)
    if not parser.rows:
        raise ValueError("no table found on the SCSTRade page")

    # Header row: locate the columns we can map to our record shape.
    header = [c.lower() for c in parser.rows[0]]

    def _col(*keywords):
        for i, name in enumerate(header):
            if any(k in name for k in keywords):
                return i
        return None

    col_ticker = _col("ticker", "code", "hisse", "symbol")
    col_price = _col("price", "fiyat", "son")
    col_pe = _col("pe", "f/k", "f/k")
    col_mcap = _col("market cap", "piyasa", "deger")
    if col_ticker is None:
        raise ValueError("could not identify the ticker column in the SCSTRade table")

    records = []
    for row in parser.rows[1:]:
        if col_ticker >= len(row):
            continue
        ticker = re.sub(r"[^A-Za-z0-9]", "", row[col_ticker]).upper()
        if not ticker:
            continue

        def _val(idx):
            if idx is None or idx >= len(row):
                return None
            return _to_float(row[idx])

        price = _val(col_price)
        pe = _val(col_pe)
        market_cap = _val(col_mcap)

        # The valuation page does not carry PEG/ROE/D-E; keep neutral values
        # so the composite score is not distorted by missing metrics.
        records.append({
            "ticker": ticker,
            "price": price if price is not None else 0.0,
            "eps": round(price / pe, 2) if price and pe else 0.0,
            "pe": pe if pe is not None else 99.0,
            "growth_pct": 0.0,
            "peg": 99.0,
            "roe_pct": 0.0,
            "debt_to_equity": 0.0,
            "market_cap_m": market_cap if market_cap is not None else 0.0,
            "source": "scstrade",
        })
    if not records:
        raise ValueError("no ticker rows parsed from the SCSTRade table")
    return records


def _fetch_scstrade_snapshot() -> list:
    """Parse the SCSTRade KMI 30 valuation table (real PSX constituents).

    The page columns are: Symbol, Name, Price, EPS Annual, EPS Latest,
    P/E, Exp P/E, Price to BV, ROE, ROA, Dividend Yield, Avg 52 Weeks Vol.
    PEG and D/E are not on the page, so they are set to neutral values
    (99.0 / 0.0) rather than invented.
    """
    resp = requests.get(
        SCSTRADE_URL, headers=SCSTRADE_HEADERS, timeout=API_TIMEOUT
    )
    resp.raise_for_status()

    parser = _TableParser()
    parser.feed(resp.text)
    if not parser.rows:
        raise ValueError("no table found on the SCSTRade page")

    header = [c.lower() for c in parser.rows[0]]

    def _col(*keywords):
        for i, name in enumerate(header):
            if any(k in name for k in keywords):
                return i
        return None

    col_ticker = _col("symbol", "ticker", "code", "hisse")
    col_price = _col("price")
    col_eps = _col("eps annual")
    col_pe = _col("p/e", "pe", "f/k")
    col_roe = _col("roe")
    if col_ticker is None:
        raise ValueError("could not identify the symbol column in the SCSTRade table")

    records = []
    for row in parser.rows[1:]:
        if col_ticker >= len(row):
            continue
        ticker = re.sub(r"[^A-Za-z0-9]", "", row[col_ticker]).upper()
        if not ticker:
            continue

        def _val(idx):
            if idx is None or idx >= len(row):
                return None
            return _to_float(row[idx])

        price = _val(col_price)
        eps = _val(col_eps)
        pe = _val(col_pe)
        roe = _val(col_roe)

        records.append({
            "ticker": ticker,
            "price": price if price is not None else 0.0,
            "eps": eps if eps is not None else 0.0,
            "pe": pe if pe is not None else 99.0,
            "growth_pct": 0.0,
            "peg": 99.0,
            "roe_pct": roe if roe is not None else 0.0,
            "debt_to_equity": 0.0,
            "market_cap_m": 0.0,
            "source": "scstrade",
        })
    if not records:
        raise ValueError("no ticker rows parsed from the SCSTRade table")
    return records


def _fetch_live(ticker: str) -> dict:
    """Fetch a single ticker's fundamentals from the live API."""
    url = f"{API_BASE_URL}/stocks/{ticker}/fundamentals"
    resp = requests.get(url, timeout=API_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    return {
        "ticker": ticker,
        "price": data["price"],
        "eps": data["eps"],
        "pe": data.get("pe", data["price"] / data["eps"] if data["eps"] else 99.0),
        "growth_pct": data.get("growth_pct", 0.0),
        "peg": data.get("peg", 99.0),
        "roe_pct": data.get("roe_pct", 0.0),
        "debt_to_equity": data.get("debt_to_equity", 0.0),
        "market_cap_m": data.get("market_cap_m", 0.0),
        "source": "live_api",
    }


def fetch_all(tickers=None) -> list:
    """Return a list of fundamental dicts for every ticker.

    Tries the live API for each ticker; on any failure (no network, missing
    dependency, bad response) falls back to the SCSTRade valuation page, and
    finally to deterministic offline sample data.
    """
    if tickers is None:
        tickers = KMI30_TICKERS

    # 1) Try the live API per ticker.
    results = []
    for ticker in tickers:
        record = None
        if requests is not None:
            try:
                record = _fetch_live(ticker)
            except Exception as exc:
                logger.warning("Live fetch failed for %s (%s).", ticker, exc)
        results.append(record)

    # 2) If the live API yielded nothing, use the real KMI 30 snapshot
    #    (the actual SCSTRade KMI 30 Index table), then the live SCSTRade
    #    page as a last resort.
    if all(r is None for r in results):
        for fetcher in (_fetch_real_snapshot, _fetch_scstrade_snapshot, _fetch_scstrade):
            try:
                scstrade = {r["ticker"]: r for r in fetcher()}
            except Exception as exc:
                logger.warning("SCSTRade fetch failed (%s).", exc)
                continue
            for i, ticker in enumerate(tickers):
                if results[i] is None and ticker in scstrade:
                    results[i] = scstrade[ticker]
            if any(r is not None for r in results):
                break

    # 3) Fill any remaining gaps with offline sample data.
    for i, ticker in enumerate(tickers):
        if results[i] is None:
            results[i] = _offline_fundamentals(ticker)
    return results
