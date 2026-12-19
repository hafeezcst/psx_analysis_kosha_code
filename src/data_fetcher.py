"""Fetch fundamental and price data for PSX stocks.

Tries the live API, then the live SCSTRade page, then the saved KMI 30
snapshot. Nothing is invented: a figure a source doesn't have is None, and a
ticker that no source has is left out.
"""

import logging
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


def _pe(pe, price, eps):
    """P/E, worked out from price and EPS if missing; None for a loss (no meaningful P/E) or when unknown."""
    if eps is not None and eps <= 0:
        return None
    if pe:
        return pe
    return round(price / eps, 2) if price and eps else None


def _roe(roe, eps):
    """ROE in percent. A profitable company can't have an ROE of exactly 0: there it means "not given"."""
    return None if roe == 0 and eps and eps > 0 else roe


def _fetch_real_snapshot() -> list:
    """Build records from the real KMI 30 snapshot (SCSTRade valuation table).

    The snapshot carries Price, EPS Annual, P/E and ROE for every real
    constituent. PEG and D/E are not on that page, so they are None.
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
            "pe": _pe(row["pe"], row["price"], row["eps"]),
            "growth_pct": None,
            "peg": None,
            "roe_pct": _roe(row["roe"], row["eps"]),
            "debt_to_equity": None,
            "market_cap_m": None,
            "source": "saved_snapshot",
        })
    if not records:
        raise ValueError("no tickers found in the real KMI 30 snapshot")
    return records


def _find_col(header, *keywords):
    """Return the index of the first header cell containing any keyword, else None."""
    for i, name in enumerate(header):
        if any(k in name for k in keywords):
            return i
    return None


def _cell_val(row, idx):
    """Return the float value of row[idx], or None if idx is missing/out of range."""
    if idx is None or idx >= len(row):
        return None
    return _to_float(row[idx])


def _fetch_scstrade_snapshot() -> list:
    """Parse the SCSTRade KSE 100 valuation table (real PSX constituents).

    The page columns are: Symbol, Name, Price, EPS Annual, EPS Latest,
    P/E, Exp P/E, Price to BV, ROE, ROA, Dividend Yield, Avg 52 Weeks Vol.
    PEG and D/E are not on the page, so they are None.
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

    col_ticker = _find_col(header, "symbol", "ticker", "code", "hisse")
    col_price = _find_col(header, "price")
    col_eps = _find_col(header, "eps annual")
    col_pe = _find_col(header, "p/e", "pe", "f/k")
    col_roe = _find_col(header, "roe")
    if col_ticker is None:
        raise ValueError("could not identify the symbol column in the SCSTRade table")

    records = []
    for row in parser.rows[1:]:
        if col_ticker >= len(row):
            continue
        ticker = re.sub(r"[^A-Za-z0-9]", "", row[col_ticker]).upper()
        if not ticker:
            continue

        price = _cell_val(row, col_price)
        eps = _cell_val(row, col_eps)
        pe = _cell_val(row, col_pe)
        roe = _cell_val(row, col_roe)

        records.append({
            "ticker": ticker,
            "price": price,
            "eps": eps,
            "pe": _pe(pe, price, eps),
            "growth_pct": None,
            "peg": None,
            "roe_pct": _roe(roe, eps),
            "debt_to_equity": None,
            "market_cap_m": None,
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
        "pe": _pe(data.get("pe"), data["price"], data["eps"]),
        "growth_pct": data.get("growth_pct"),
        "peg": data.get("peg"),
        "roe_pct": _roe(data.get("roe_pct"), data["eps"]),
        "debt_to_equity": data.get("debt_to_equity"),
        "market_cap_m": data.get("market_cap_m"),
        "source": "live_api",
    }


def fetch_all(tickers=None) -> list:
    """Return one record per ticker that a real source knows, in the order asked.

    Sources, best first: the live API, the live SCSTRade page, the saved KMI 30
    snapshot. Tickers that none of them has are left out, never filled in.
    """
    if tickers is None:
        tickers = KMI30_TICKERS
    tickers = list(dict.fromkeys(tickers))
    results = {}

    if requests is None:
        logger.warning("The requests package is missing, so no live data can be fetched.")
    elif "example.com" in API_BASE_URL:
        logger.warning("No live API is set up (API_BASE_URL is a placeholder address); skipping it.")
    else:
        for ticker in tickers:
            try:
                results[ticker] = _fetch_live(ticker)
            except Exception as exc:
                logger.warning("Live fetch failed for %s (%s).", ticker, exc)

    for name, fetcher in (("SCSTRade page", _fetch_scstrade_snapshot),
                          ("saved snapshot", _fetch_real_snapshot)):
        if len(results) == len(tickers):
            break
        try:
            found = {r["ticker"]: r for r in fetcher()}
        except Exception as exc:
            logger.warning("%s: no data (%s).", name, exc)
            continue
        for ticker in tickers:
            if ticker not in results and ticker in found:
                results[ticker] = found[ticker]

    missing = [t for t in tickers if t not in results]
    if missing:
        logger.warning("No real data for %d of %d tickers; they are left out.", len(missing), len(tickers))
        logger.debug("Left out: %s", ", ".join(missing))
    return [results[t] for t in tickers if t in results]
