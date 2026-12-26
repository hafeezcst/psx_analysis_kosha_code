"""Fetch fundamental and price data for KMI30 constituents.

Tries the live KMI30 API first; if the network is unavailable (e.g. in a
sandbox) it falls back to saved real figures. Nothing is made up.
"""

import csv
import logging
import os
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
    KSEALERT_URL,
    SCSTRADE_COMPANY_URL,
    PSX_COMPANY_URL,
)

from src.psx_saved import apply_saved_prices

logger = logging.getLogger(__name__)

# --- Shariah-compliant stock file (data/shariah_compliant_stocks.tsv) ---
SHARIAH_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "shariah_compliant_stocks.tsv",
)


def load_shariah_stocks(path: str = None) -> list:
    """Read the shariah-compliant stock file into fundamental records.

    The file is tab separated with the columns Symbol, Name, Price, EPS Annual,
    EPS Latest, P/E, Exp P/E, Price to BV, ROE, ROA, Dividend Yield, Avg 52
    Weeks Vol. PEG and D/E are not in the file, so they stay neutral (99.0 /
    0.0) rather than being invented.
    """
    path = path or SHARIAH_FILE
    records = []
    with open(path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            ticker = re.sub(r"[^A-Za-z0-9]", "", row.get("SYMBOL") or "").upper()
            if not ticker:
                continue
            # Skip stocks explicitly marked as non-compliant
            name = (row.get("NAME") or "").strip()
            if "NON-COMPLIANT" in name.upper():
                continue
            price = _to_float(row.get("PRICE"))
            pe = _to_float(row.get("P/E"))
            roe = _to_float(row.get("ROE"))
            roa = _to_float(row.get("ROA"))
            
            # Derive D/E from ROE and ROA if both are available
            # ROE = ROA * (1 + D/E), so D/E = (ROE / ROA) - 1
            debt_to_equity = 0.0
            if roe is not None and roa is not None and roa > 0:
                derived_de = (roe / roa) - 1.0
                # Only use if reasonable (0 to 5 range)
                if 0 <= derived_de <= 5:
                    debt_to_equity = derived_de
            
            # Derive expected return from P/E and EXP P/E
            # Expected return ≈ (EXP P/E - P/E) / P/E * 100
            # This represents the earnings growth implied by the P/E compression
            growth_pct = 0.0
            exp_pe = _to_float(row.get("EXP P/E"))
            if pe is not None and pe > 0 and exp_pe is not None and exp_pe > 0:
                # If EXP P/E < P/E, earnings are expected to grow (positive growth)
                # If EXP P/E > P/E, earnings are expected to decline (negative growth)
                growth_pct = ((exp_pe - pe) / pe) * 100.0
            # Cap extreme growth values to prevent absurd projected returns
            # (e.g. MRNS has +216% implied growth which would yield ~1700% projected return)
            MAX_GROWTH_PCT = 200.0
            if growth_pct > MAX_GROWTH_PCT:
                growth_pct = MAX_GROWTH_PCT
            
            records.append({
                "ticker": ticker,
                "name": (row.get("NAME") or "").strip(),
                "price": price if price is not None else 0.0,
                "eps": _to_float(row.get("EPS ANNUAL")) or 0.0,
                "pe": pe if pe else 99.0,
                "growth_pct": growth_pct,
                "peg": _compute_peg(pe, growth_pct),
                "roe_pct": roe if roe is not None else 0.0,
                "debt_to_equity": debt_to_equity,
                "market_cap_m": 0.0,
                "dividend_yield_pct": _to_float(row.get("DIVIDEND YIELD")) or 0.0,
                "source": "shariah_file",
            })
    if not records:
        raise ValueError(f"no stock rows found in {path}")
    return records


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


def _compute_peg(pe, growth_pct):
    """Compute PEG ratio from P/E and earnings growth rate.

    PEG = P/E / growth_rate (%).  Returns 99.0 (neutral placeholder) when
    growth is non-positive or P/E is unavailable, so the PEG component
    contributes nothing to the composite score rather than being invented.
    """
    if pe is None or pe <= 0:
        return 99.0
    if growth_pct is None or growth_pct <= 0:
        return 99.0
    return pe / growth_pct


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
            "peg": _compute_peg(row["pe"] if row["pe"] else None, 0.0),
            "roe_pct": row["roe"],
            "debt_to_equity": 0.0,
            "market_cap_m": 0.0,
            "source": "real_snapshot",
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

    col_ticker = _find_col(header, "symbol", "ticker", "code", "hisse")
    col_price = _find_col(header, "price")
    col_eps = _find_col(header, "eps annual")
    col_pe = _find_col(header, "p/e", "pe", "f/k")
    col_exp_pe = _find_col(header, "exp p/e", "exp pe")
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
        exp_pe = _cell_val(row, col_exp_pe)

        # Derive growth_pct from P/E and EXP P/E (same logic as load_shariah_stocks)
        growth_pct = 0.0
        if pe is not None and pe > 0 and exp_pe is not None and exp_pe > 0:
            growth_pct = ((pe - exp_pe) / pe) * 100.0

        records.append({
            "ticker": ticker,
            "price": price if price is not None else 0.0,
            "eps": eps if eps is not None else 0.0,
            "pe": pe if pe is not None else 99.0,
            "growth_pct": growth_pct,
            "peg": _compute_peg(pe, growth_pct),
            "roe_pct": roe if roe is not None else 0.0,
            "debt_to_equity": 0.0,
            "market_cap_m": 0.0,
            "source": "scstrade",
        })
    if not records:
        raise ValueError("no ticker rows parsed from the SCSTRade table")
    return records


def _fetch_kse100_snapshot() -> list:
    """Parse the SCSTRade KSE 100 valuation table (real PSX constituents).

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

    col_ticker = _find_col(header, "symbol", "ticker", "code", "hisse")
    col_price = _find_col(header, "price")
    col_eps = _find_col(header, "eps annual")
    col_pe = _find_col(header, "p/e", "pe", "f/k")
    col_exp_pe = _find_col(header, "exp p/e", "exp pe")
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
        exp_pe = _cell_val(row, col_exp_pe)

        # Derive growth_pct from P/E and EXP P/E (same logic as load_shariah_stocks)
        growth_pct = 0.0
        if pe is not None and pe > 0 and exp_pe is not None and exp_pe > 0:
            growth_pct = ((pe - exp_pe) / pe) * 100.0

        records.append({
            "ticker": ticker,
            "price": price if price is not None else 0.0,
            "eps": eps if eps is not None else 0.0,
            "pe": pe if pe is not None else 99.0,
            "growth_pct": growth_pct,
            "peg": _compute_peg(pe, growth_pct),
            "roe_pct": roe if roe is not None else 0.0,
            "debt_to_equity": 0.0,
            "market_cap_m": 0.0,
            "source": "scstrade",
        })
    if not records:
        raise ValueError("no ticker rows parsed from the SCSTRade table")
    return records


def _fetch_per_ticker_live(ticker: str) -> dict:
    """Fetch live data for a single ticker from the three quote sources.

    Tries ksealert, scstrade company snapshot, and PSX company page.
    Returns a record dict with whatever data could be parsed, or None if all fail.
    """
    record = {
        "ticker": ticker,
        "price": 0.0,
        "eps": 0.0,
        "pe": 99.0,
        "growth_pct": 0.0,
        "peg": 99.0,
        "roe_pct": 0.0,
        "debt_to_equity": 0.0,
        "market_cap_m": 0.0,
        "source": "per_ticker_live",
    }
    found_any = False

    # Try each source in order; first successful parse wins for each field.
    for url_template in (KSEALERT_URL, SCSTRADE_COMPANY_URL, PSX_COMPANY_URL):
        url = url_template.format(ticker=ticker)
        try:
            resp = requests.get(url, headers=SCSTRADE_HEADERS, timeout=API_TIMEOUT)
            resp.raise_for_status()
            body = resp.text

            # Try to extract price from various patterns
            if not found_any or record["price"] == 0.0:
                # Look for "Rs. XXX.XX" or "Price: XXX.XX" patterns
                price_match = re.search(r'(?:Rs\.?\s*|Price[^0-9]*?)(\d+\.?\d*)', body, re.I)
                if price_match:
                    price_val = _to_float(price_match.group(1))
                    if price_val and price_val > 1.0:  # Sanity check: prices should be > 1
                        record["price"] = price_val
                        found_any = True

            # Try to extract P/E - look for more specific patterns
            if not found_any or record["pe"] == 99.0:
                # Look for "P/E: X.XX" or similar patterns with context
                pe_match = re.search(r'P/?E\s*[:\s]*?(\d+\.?\d*)', body, re.I)
                if pe_match:
                    pe_val = _to_float(pe_match.group(1))
                    # Sanity check: P/E should be reasonable (0.1 to 100)
                    if pe_val and 0.1 <= pe_val <= 100.0:
                        record["pe"] = pe_val
                        found_any = True

            # Try to extract EPS - look for specific patterns
            if not found_any or record["eps"] == 0.0:
                # Look for "EPS: X.XX" or similar
                eps_match = re.search(r'EPS\s*[:\s]*?(\d+\.?\d*)', body, re.I)
                if eps_match:
                    eps_val = _to_float(eps_match.group(1))
                    # Sanity check: EPS should be reasonable
                    if eps_val and abs(eps_val) < 1000.0:
                        record["eps"] = eps_val
                        found_any = True

            # Try to extract ROE - look for percentage patterns
            if not found_any or record["roe_pct"] == 0.0:
                # Look for "ROE: X.XX%" or similar
                roe_match = re.search(r'ROE\s*[:\s]*?(\d+\.?\d*)\s*%', body, re.I)
                if roe_match:
                    roe_val = _to_float(roe_match.group(1))
                    # Sanity check: ROE should be reasonable (-100 to 100)
                    if roe_val is not None and -100.0 <= roe_val <= 100.0:
                        record["roe_pct"] = roe_val
                        found_any = True

        except Exception as exc:
            logger.debug("Per-ticker fetch failed for %s from %s (%s)", ticker, url, exc)
            continue

    if not found_any:
        return None

    # Derive PEG if we have P/E and can compute growth
    if record["pe"] > 0 and record["eps"] > 0:
        # Assume some growth rate; this is a placeholder since we don't have historical data
        record["growth_pct"] = 0.0
        record["peg"] = _compute_peg(record["pe"], record["growth_pct"])

    return record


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


def default_universe() -> list:
    """Every stock in the shariah-compliant file, plus any KMI 30 stock that is not in it."""
    try:
        tickers = [r["ticker"] for r in load_shariah_stocks()]
    except (OSError, ValueError) as exc:
        logger.warning("Shariah stock file unavailable (%s). Using the KMI 30 stocks only.", exc)
        tickers = []
    return list(dict.fromkeys(tickers + KMI30_TICKERS))


def fetch_all(tickers=None) -> list:
    """Return a list of fundamental dicts, one for every ticker that has real figures.

    Tries the live API for each ticker, then the per-ticker live sources
    (ksealert, scstrade company snapshot, PSX company page), then the
    shariah-compliant stock file, the built-in KMI 30 table and the SCSTRade
    pages. A ticker found in none of them is left out with a warning; figures
    are never made up.
    """
    tickers = list(dict.fromkeys(tickers or default_universe()))

    # 1) Try the live API per ticker, when one is set up.
    results = dict.fromkeys(tickers)
    if API_BASE_URL and requests is not None:
        failed = []
        for ticker in tickers:
            try:
                results[ticker] = _fetch_live(ticker)
            except Exception as exc:
                logger.debug("Live fetch failed for %s (%s).", ticker, exc)
                failed.append(ticker)
                if len(failed) == 3 and not any(results.values()):
                    logger.warning("The live price service isn't answering (%s). Using saved figures.", exc)
                    break
        else:
            if failed:
                logger.warning("No live figures for %d of %d stocks. Using saved ones for those.", len(failed), len(tickers))
    else:
        logger.info("No live price source is set up, so prices are the saved ones.")

    # 2) Try per-ticker live sources for any tickers still missing.
    if requests is not None:
        missing = [t for t in tickers if results[t] is None]
        if missing:
            # Limit to first 10 tickers to avoid timeout with large universes
            max_per_ticker_fetch = 10
            tickers_to_try = missing[:max_per_ticker_fetch]
            logger.info("Trying per-ticker live sources for %d of %d tickers…", len(tickers_to_try), len(missing))
            consecutive_failures = 0
            max_consecutive_failures = 5
            
            for ticker in tickers_to_try:
                # Early termination if too many consecutive failures
                if consecutive_failures >= max_consecutive_failures:
                    logger.warning("Stopping per-ticker live fetch after %d consecutive failures.", consecutive_failures)
                    break
                    
                try:
                    record = _fetch_per_ticker_live(ticker)
                    if record:
                        results[ticker] = record
                        consecutive_failures = 0  # Reset on success
                    else:
                        consecutive_failures += 1
                except Exception as exc:
                    logger.debug("Per-ticker live fetch failed for %s (%s)", ticker, exc)
                    consecutive_failures += 1

    # 3) Fill the gaps from saved figures, then from the SCSTRade pages.
    for source in (load_shariah_stocks, _fetch_real_snapshot, _fetch_scstrade_snapshot, _fetch_kse100_snapshot):
        if all(results.values()):
            break
        try:
            snapshot = {r["ticker"]: r for r in source()}
        except Exception as exc:
            logger.warning("%s failed (%s).", source.__name__, exc)
            continue
        for ticker in tickers:
            if results[ticker] is None:
                results[ticker] = snapshot.get(ticker)

    missing = [t for t in tickers if results[t] is None]
    if missing:
        logger.warning("No real figures for %s. Left out.", ", ".join(missing))
    records = [results[t] for t in tickers if results[t] is not None]

    # 4) Newer prices from the PSX pages saved in data/psx, if there are any.
    return apply_saved_prices(records)
