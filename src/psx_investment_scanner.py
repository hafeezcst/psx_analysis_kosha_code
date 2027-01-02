#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
psx investment scanner.py — Pakistan Stock Exchange (PSX) Top-N Investment Screener
=======================================================================

Searches the full Pakistan Stock Exchange universe (all PSX-listed
equities, ~480 symbols) and ranks the best investment candidates using
a configurable multi-factor scoring model built on live fundamentals:

  * Value        — trailing P/E ratio (lower is better)
  * Quality      — return on equity (higher is better)
  * Income       — current dividend yield (higher is better, winsorized)
  * Momentum     — 1-year price performance (higher is better)
  * Monthly Momentum — 1-month price performance (higher is better)
  * Liquidity    — market capitalisation + 10-day average volume

Data source: TradingView's public market scanner endpoint for the
Karachi Stock Exchange (exchange code "PSX"). No API key required.
The script uses ONLY the Python standard library, so it runs on any
machine with Python 3.6+ — no pip installs needed.

Usage examples (the filename contains spaces — always quote it)
---------------------------------------------------------------
  python3 "psx investment scanner.py"                        # entry stocks (policy band 20-25)
  python3 "psx investment scanner.py" --top 25                 # max allowed entry stocks
  python3 "psx investment scanner.py" --exit-top 20             # also list weakest candidates
  python3 "psx investment scanner.py" --tickers HBL,UBL,OGDC,PPL,FFC,MARI
  python3 "psx investment scanner.py" --sector bank          # only bank-sector companies
  python3 "psx investment scanner.py" --export picks.csv     # save results to CSV
  python3 "psx investment scanner.py" --weights pe=0.4,div=0.3,roe=0.1,mom=0.1,liq=0.1
  python3 "psx investment scanner.py" --notify all               # email/telegram/discord (see notify_config.json)
  python3 "psx investment scanner.py" --no-shariah               # disable Shariah screening
  python3 "psx investment scanner.py" --json                 # machine-readable output

Recommendation band policy: entry and exit recommendation lists are
always clamped to 20-25 stocks (MIN/MAX_RECOMMENDATIONS), per user policy.

Shariah screening (default ON, --no-shariah to disable):
  * Business screen — conventional banks/insurance and other Finance-sector
    companies, plus alcohol, tobacco, gambling, weapons and adult businesses,
    are excluded — unless the company is an Islamic-finance institution
    (name contains islamic/islami/meezan/baraka/takaful).
  * Financial screen — interest-bearing debt / market cap must be below 1/3
    (AAOIFI-style). Skipped for Islamic banks (their debt = deposits).

DISCLAIMER: For information only — not financial advice.
"""

import argparse
import csv
import json
import math
import os
import smtplib
import ssl
import sys
import time
import urllib.error
import urllib.request
from email.message import EmailMessage

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

SCANNER_URL = "https://scanner.tradingview.com/pakistan/scan"
EXCHANGE_PREFIX = "PSX"

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

# Columns requested from the scanner (all verified to exist for PSX).
SCAN_COLUMNS = [
    "name",
    "description",
    "sector",
    "industry",
    "exchange",
    "type",
    "close",
    "change",
    "market_cap_basic",
    "price_earnings_ttm",          # trailing P/E
    "earnings_per_share_diluted_ttm",
    "return_on_equity",            # ROE %
    "return_on_assets",            # ROA %
    "dividends_yield_current",     # dividend yield %
    "net_income_ttm",
    "total_debt",
    "net_margin",
    "current_ratio",
    "Perf.W",                      # 1-week performance %
    "Perf.1M",                     # 1-month performance %
    "Perf.6M",
    "Perf.Y",                      # 1-year performance %
    "price_52_week_high",
    "price_52_week_low",
    "average_volume_10d_calc",
]

# Default factor weights (must sum to ~1.0; they are normalised anyway).
DEFAULT_WEIGHTS = {
    "pe": 0.25,    # value
    "roe": 0.20,   # quality
    "div": 0.20,   # income
    "mom": 0.10,   # momentum (1-year performance)
    "mom_m": 0.05, # monthly momentum (1-month performance)
    "liq": 0.20,   # liquidity (market cap + volume)
}

# Strategy presets for different investment mandates
STRATEGY_PRESETS = {
    "balanced": {
        "pe": 0.30,    # Value (PE / Earnings Yield)
        "roe": 0.30,   # Quality (ROE / Margins)
        "mom": 0.20,   # Momentum (1Y Return)
        "mom_m": 0.05, # Monthly Momentum (1M Return)
        "div": 0.15,   # Yield (Div / Payout)
        "liq": 0.0,    # Liquidity (pass/fail gate only)
    },
    "defensive": {
        "pe": 0.30,    # Value (PE / Earnings Yield)
        "roe": 0.25,   # Quality (ROE / Margins)
        "mom": 0.10,   # Momentum (1Y Return)
        "mom_m": 0.05, # Monthly Momentum (1M Return)
        "div": 0.30,   # Yield (Div / Payout)
        "liq": 0.0,    # Liquidity (pass/fail gate only)
    },
}

# Dividend yields above this are treated as suspicious (one-off payments /
# collapsing share prices) and winsorised before scoring.
DIV_YIELD_CAP = 25.0

# Policy band: recommendation lists must always contain between these
# many stocks (enforced by clamp_rec_count on --top / --exit-top).
MIN_RECOMMENDATIONS = 20
MAX_RECOMMENDATIONS = 25

REQUEST_TIMEOUT = 30          # seconds
MAX_RETRIES = 4              # network retries with exponential backoff

# Default notification config template. Written to notify_config.json (next to
# this script) on first use with --notify; fill in credentials there.
NOTIFY_TEMPLATE = {
    "email": {
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 465,
        "security": "ssl",
        "username": "",
        "password": "",
        "from": "",
        "to": ["hafeezcst@gmail.com"],
        "attach_csv": True,
    },
    "telegram": {
        "bot_token": "",
        "chat_id": "",
        "send_document": False,
    },
    "discord": {
        "webhook_url": "",
        "send_file": False,
    },
}

DEFAULT_NOTIFY_CONFIG = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "notify_config.json")

# --- Shariah screening (business + financial screens) ----------------------
# Business screen: companies whose name/sector/industry/description match one
# of these keywords are excluded (haram or riba-based core business).
SHARIAH_EXCLUDE_KEYWORDS = [
    "bank", "insurance", "alcohol", "brewer", "brewery", "wine",
    "tobacco", "cigarette", "gambling", "casino", "betting", "lottery",
    "pork", "swine", "weapon", "ammunition", "munitions", "defense",
    "defence", "adult", "pornograph",
]
# Companies whose NAME contains one of these keywords are Islamic-finance
# institutions and bypass the business screen.
SHARIAH_ISLAMIC_KEYWORDS = ["islamic", "islami", "meezan", "baraka", "takaful"]
# Financial screen (AAOIFI-style): interest-bearing debt / market cap must be
# below this limit (1/3). Skipped for Islamic banks (their "debt" is deposits).
SHARIAH_DEBT_MCAP_LIMIT = 1.0 / 3.0


# --------------------------------------------------------------------------
# Network helpers
# --------------------------------------------------------------------------

def _post_scan(payload, timeout=REQUEST_TIMEOUT):
    """POST a scan payload to the TradingView scanner with retries."""
    body = json.dumps(payload).encode("utf-8")
    last_err = None

    for attempt in range(MAX_RETRIES + 1):
        try:
            req = urllib.request.Request(
                SCANNER_URL,
                data=body,
                headers={
                    "User-Agent": USER_AGENT,
                    "Content-Type": "application/json",
                    "Accept": "*/*",
                    "Origin": "https://www.tradingview.com",
                    "Referer": "https://www.tradingview.com/",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))

        except urllib.error.HTTPError as e:
            last_err = e
            # 429 (rate limit) and 5xx are retryable; honour Retry-After.
            if e.code not in (429, 500, 502, 503, 504):
                raise
            retry_after = e.headers.get("Retry-After") if e.headers else None
            delay = float(retry_after) if (retry_after or "").isdigit() else min(2 ** attempt, 16)
            sys.stderr.write(
                "[warn] HTTP %s from scanner; retrying in %.1fs (%d/%d)\n"
                % (e.code, delay, attempt + 1, MAX_RETRIES)
            )
            time.sleep(delay)

        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = e
            delay = min(2 ** attempt, 16)
            sys.stderr.write(
                "[warn] network error (%s); retrying in %.1fs (%d/%d)\n"
                % (e, delay, attempt + 1, MAX_RETRIES)
            )
            time.sleep(delay)

    raise RuntimeError("Scanner unreachable after %d attempts: %s"
                       % (MAX_RETRIES + 1, last_err))


def scan(tickers=None, columns=None):
    """
    Query the PSX scanner.

    * tickers=None  -> scan the whole Pakistan market
    * tickers=[...] -> scan only those symbols (bare or PSX:-prefixed)
    """
    columns = columns or SCAN_COLUMNS
    symbols = {"tickers": [], "query": {"types": []}}
    if tickers:
        symbols["tickers"] = list(tickers)

    payload = {
        "filter": [],
        "options": {"lang": "en"},
        "symbols": symbols,
        "columns": columns,
        "sort": {"sortBy": "market_cap_basic", "sortOrder": "desc"},
        "range": [0, 1000],
    }
    raw = _post_scan(payload)

    rows = []
    for item in raw.get("data", []) or []:
        if isinstance(item, dict):
            vals = item.get("d", [])
        else:  # defensive: some responses return plain lists
            vals = item
        row = {"_symbol": (item.get("s") if isinstance(item, dict) else "")
               or (vals[0] if vals else "")}
        for i, col in enumerate(columns):
            row[col] = vals[i] if i < len(vals) else None
        rows.append(row)
    return rows


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------

def _to_float(v):
    if v is None or v == "" or v == "N/A":
        return None
    try:
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


def _avg_monthly_gain(perf_y):
    """Calculate average monthly gain from yearly performance percentage."""
    if perf_y is None:
        return None
    return perf_y / 12.0


def _percentile_scores(values, missing=0.0, invert=False):
    """
    Map a list of numbers (None allowed) to 0..100 percentile scores.
    Ties get the average rank. `missing` is the score given to None inputs.
    If invert=True, lower raw values score higher (used for P/E).
    """
    n = len(values)
    scores = [missing] * n
    valid = [(v, i) for i, v in enumerate(values) if v is not None]
    if not valid:
        return scores

    valid.sort(key=lambda t: t[0])
    m = len(valid)
    i = 0
    ranked = []
    while i < m:
        j = i
        while j + 1 < m and valid[j + 1][0] == valid[i][0]:
            j += 1
        avg_rank = (i + j) / 2.0
        for k in range(i, j + 1):
            ranked.append((valid[k][1], avg_rank))
        i = j + 1

    for orig_i, rank in ranked:
        pct = 100.0 * rank / (m - 1) if m > 1 else 50.0
        scores[orig_i] = 100.0 - pct if invert else pct
    return scores


def score_rows(rows, weights):
    """
    Add per-factor 0..100 scores and a weighted total (0..100) to each row.
    Factors with no usable data across the whole universe score 0 for everyone.
    """
    if not rows:
        return rows

    pe_raw = [_to_float(r.get("price_earnings_ttm")) for r in rows]
    # Negative or zero P/E means losses -> treat as worst value score.
    pe_for_score = [None if (v is None or v <= 0) else v for v in pe_raw]
    pe_scores = _percentile_scores(pe_for_score, missing=0.0, invert=True)

    roe_scores = _percentile_scores(
        [_to_float(r.get("return_on_equity")) for r in rows], missing=0.0)

    div_scores = _percentile_scores(
        [(_to_float(r.get("dividends_yield_current")) or 0.0) for r in rows],
        missing=0.0)
    # Winsorise extreme yields before ranking is handled by capping values:
    capped = [min(v, DIV_YIELD_CAP) for v in
              [(_to_float(r.get("dividends_yield_current")) or 0.0) for r in rows]]
    div_scores = _percentile_scores(capped, missing=0.0)

    mom_scores = _percentile_scores(
        [_to_float(r.get("Perf.Y")) for r in rows], missing=50.0)

    mom_m_scores = _percentile_scores(
        [_to_float(r.get("Perf.1M")) for r in rows], missing=50.0)

    liq_raw = []
    for r in rows:
        mcap = _to_float(r.get("market_cap_basic"))
        vol = _to_float(r.get("average_volume_10d_calc"))
        parts = []
        if mcap and mcap > 0:
            parts.append(math.log10(mcap))
        if vol and vol > 0:
            parts.append(math.log10(vol))
        liq_raw.append(sum(parts) / len(parts) if parts else None)
    liq_scores = _percentile_scores(liq_raw, missing=0.0)

    total_w = sum(weights.values()) or 1.0
    w = {k: v / total_w for k, v in weights.items()}

    for i, r in enumerate(rows):
        r["_score_pe"] = pe_scores[i]
        r["_score_roe"] = roe_scores[i]
        r["_score_div"] = div_scores[i]
        r["_score_mom"] = mom_scores[i]
        r["_score_mom_m"] = mom_m_scores[i]
        r["_score_liq"] = liq_scores[i]
        r["_total"] = (
            w.get("pe", 0) * pe_scores[i]
            + w.get("roe", 0) * roe_scores[i]
            + w.get("div", 0) * div_scores[i]
            + w.get("mom", 0) * mom_scores[i]
            + w.get("mom_m", 0) * mom_m_scores[i]
            + w.get("liq", 0) * liq_scores[i]
        )
    rows.sort(key=lambda r: r["_total"], reverse=True)
    return rows


# --------------------------------------------------------------------------
# Filtering
# --------------------------------------------------------------------------

def filter_rows(rows, min_mcap, min_volume, sector=None, only_common=True):
    kept = []
    for r in rows:
        if only_common:
            t = (r.get("type") or "").lower()
            if t and t not in ("stock", "common stock", "equity"):
                continue
        mcap = _to_float(r.get("market_cap_basic"))
        if min_mcap is not None and (mcap is None or mcap < min_mcap):
            continue
        vol = _to_float(r.get("average_volume_10d_calc"))
        if min_volume is not None and (vol is not None and vol < min_volume):
            continue
        if sector:
            hay = " ".join(str(r.get(k) or "") for k in ("sector", "industry", "description"))
            if sector.lower() not in hay.lower():
                continue
        kept.append(r)
    return kept


def shariah_ok(row):
    """Shariah-compliance screen for a raw scanner row.

    Business screen: rejects companies whose name/description/sector/industry
    match an exclusion keyword (conventional banks, insurance, alcohol,
    tobacco, gambling, weapons, etc.) — unless the company name contains an
    Islamic-finance keyword. Conventional Finance-sector companies (banks,
    leasing, cheque discounting) are riba-based and rejected unless Islamic.

    Financial screen (AAOIFI-style): interest-bearing debt / market cap must
    be below 1/3. Skipped for Islamic banks, where total debt is really
    customer deposits (ratio not meaningful).
    """
    name = "%s %s" % (row.get("name") or "", row.get("description") or "")
    sector_industry = "%s %s" % (row.get("sector") or "", row.get("industry") or "")
    name_lower = name.lower()

    # Islamic-finance institutions pass the business screen by definition.
    if any(k in name_lower for k in SHARIAH_ISLAMIC_KEYWORDS):
        return True

    combined = (name + " " + sector_industry).lower()
    if any(k in combined for k in SHARIAH_EXCLUDE_KEYWORDS):
        return False
    if "finance" in sector_industry.lower():
        return False

    # Financial screen: debt / market cap < 1/3 (when data is available).
    debt = _to_float(row.get("total_debt"))
    mcap = _to_float(row.get("market_cap_basic"))
    if debt is not None and mcap and mcap > 0:
        if debt / mcap > SHARIAH_DEBT_MCAP_LIMIT:
            return False

    return True


# --------------------------------------------------------------------------
# Output formatting
# --------------------------------------------------------------------------

def _fmt(v, spec="--"):
    if v is None or v == "":
        return spec
    if isinstance(v, float):
        if abs(v) >= 1000:
            return "{:,.0f}".format(v)
        return "{:,.2f}".format(v)
    return str(v)


def _truncate(s, width):
    s = str(s or "")
    return s if len(s) <= width else s[: width - 1] + "…"


def clamp_rec_count(n, label):
    """Enforce the 20-25 recommendation band (user policy)."""
    clamped = max(MIN_RECOMMENDATIONS, min(MAX_RECOMMENDATIONS, n))
    if clamped != n:
        sys.stderr.write("[info] %s=%d clamped to %d (policy: %d-%d recommendation stocks)\n"
                         % (label, n, clamped, MIN_RECOMMENDATIONS, MAX_RECOMMENDATIONS))
    return clamped


def _grid_text(header, lines):
    """Return an aligned fixed-width table as a string."""
    widths = [max(len(h), max((len(row[c]) for row in lines), default=0))
              for c, h in enumerate(header)]
    fmt = "  ".join("%%-%ds" % w for w in widths)
    out = [fmt % header, "-+-".join("-" * w for w in widths)]
    out.extend(fmt % row for row in lines)
    return "\n".join(out)


def _grid(header, lines):
    print(_grid_text(header, lines))


def entry_table_lines(rows):
    header = ("RK", "SYMBOL", "COMPANY", "SECTOR", "PRICE", "MCAP(B)",
              "P/E", "ROE%", "DIV%", "1M%", "1Y%", "AVG/MO%", "VOL10D", "SCORE")
    lines = []
    for i, r in enumerate(rows, 1):
        mcap_b = _to_float(r.get("market_cap_basic"))
        mcap_b = "{:,.1f}".format(mcap_b / 1e9) if mcap_b else "--"
        perf_y = _to_float(r.get("Perf.Y"))
        avg_mo = _avg_monthly_gain(perf_y)
        lines.append((
            str(i),
            _truncate(r.get("_symbol") or r.get("name"), 8),
            _truncate(r.get("description") or r.get("name"), 30),
            _truncate(r.get("sector"), 18),
            _fmt(_to_float(r.get("close"))),
            mcap_b,
            _fmt(_to_float(r.get("price_earnings_ttm"))),
            _fmt(_to_float(r.get("return_on_equity"))),
            _fmt(_to_float(r.get("dividends_yield_current"))),
            _fmt(_to_float(r.get("Perf.1M"))),
            _fmt(perf_y),
            _fmt(avg_mo),
            _fmt(_to_float(r.get("average_volume_10d_calc"))),
            "{:.1f}".format(r.get("_total", 0.0)),
        ))

    return header, lines


def print_table(rows, title=""):
    if title:
        print("\n" + title)
        print("=" * len(title))
    header, lines = entry_table_lines(rows)
    _grid(header, lines)


def exit_reasons(r):
    """Short human-readable reasons why a stock lands on the exit list."""
    reasons = []
    pe = _to_float(r.get("price_earnings_ttm"))
    if pe is None or pe <= 0:
        reasons.append("loss-making / no valid P/E")
    dy = _to_float(r.get("dividends_yield_current")) or 0.0
    if dy <= 0:
        reasons.append("no dividend")
    perf = _to_float(r.get("Perf.Y"))
    if perf is not None and perf < 0:
        reasons.append("1Y decline %.0f%%" % perf)
    roe = _to_float(r.get("return_on_equity"))
    if roe is not None and roe < 8:
        reasons.append("weak ROE (%.0f%%)" % roe)
    vol = _to_float(r.get("average_volume_10d_calc"))
    if vol is not None and vol < 50000:
        reasons.append("illiquid")
    return "; ".join(reasons) if reasons else "lowest composite score"


def exit_table_lines(rows):
    header = ("RK", "SYMBOL", "COMPANY", "SECTOR", "PRICE", "MCAP(B)",
              "P/E", "ROE%", "DIV%", "1M%", "1Y%", "AVG/MO%", "SCORE", "EXIT REASONS")
    lines = []
    for i, r in enumerate(rows, 1):
        mcap_b = _to_float(r.get("market_cap_basic"))
        mcap_b = "{:,.1f}".format(mcap_b / 1e9) if mcap_b else "--"
        perf_y = _to_float(r.get("Perf.Y"))
        avg_mo = _avg_monthly_gain(perf_y)
        lines.append((
            str(i),
            _truncate(r.get("_symbol") or r.get("name"), 8),
            _truncate(r.get("description") or r.get("name"), 26),
            _truncate(r.get("sector"), 16),
            _fmt(_to_float(r.get("close"))),
            mcap_b,
            _fmt(_to_float(r.get("price_earnings_ttm"))),
            _fmt(_to_float(r.get("return_on_equity"))),
            _fmt(_to_float(r.get("dividends_yield_current"))),
            _fmt(_to_float(r.get("Perf.1M"))),
            _fmt(perf_y),
            _fmt(avg_mo),
            "{:.1f}".format(r.get("_total", 0.0)),
            _truncate(exit_reasons(r), 42),
        ))
    return header, lines


def print_exit_table(rows, total_scored):
    print("\nPSX_Exit_Stocks — %d WEAKEST CANDIDATES (avoid / consider exiting; %d scored)"
          % (len(rows), total_scored))
    print("=" * 86)
    header, lines = exit_table_lines(rows)
    _grid(header, lines)


def print_factor_breakdown(rows, n):
    print("\nFactor scores for top %d (0-100 percentile within the universe):" % n)
    header = ("RK", "SYMBOL", "VALUE(P/E)", "QUALITY(ROE)", "INCOME(DIV)",
              "MOMENTUM(1Y)", "MOMENTUM(1M)", "LIQUIDITY", "TOTAL")
    lines = []
    for i, r in enumerate(rows[:n], 1):
        lines.append((
            str(i),
            _truncate(r.get("_symbol"), 8),
            "{:.0f}".format(r.get("_score_pe", 0)),
            "{:.0f}".format(r.get("_score_roe", 0)),
            "{:.0f}".format(r.get("_score_div", 0)),
            "{:.0f}".format(r.get("_score_mom", 0)),
            "{:.0f}".format(r.get("_score_mom_m", 0)),
            "{:.0f}".format(r.get("_score_liq", 0)),
            "{:.1f}".format(r.get("_total", 0.0)),
        ))
    _grid(header, lines)


def export_csv(rows, path):
    fields = ["rank", "symbol", "company", "sector", "industry", "price",
              "market_cap_pkr", "pe_ttm", "eps_ttm", "roe_pct", "roa_pct",
              "dividend_yield_pct", "perf_1m_pct", "perf_1y_pct", "avg_monthly_gain_pct", "perf_6m_pct",
              "avg_volume_10d", "net_income_ttm", "total_debt_pkr",
              "net_margin_pct",
              "current_ratio", "score_value", "score_quality",
              "score_income", "score_momentum", "score_momentum_monthly", "score_liquidity",
              "total_score"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for i, r in enumerate(rows, 1):
            perf_y = _to_float(r.get("Perf.Y"))
            avg_mo = _avg_monthly_gain(perf_y)
            w.writerow([
                i,
                r.get("_symbol"),
                r.get("description") or r.get("name"),
                r.get("sector"),
                r.get("industry"),
                _to_float(r.get("close")),
                _to_float(r.get("market_cap_basic")),
                _to_float(r.get("price_earnings_ttm")),
                _to_float(r.get("earnings_per_share_diluted_ttm")),
                _to_float(r.get("return_on_equity")),
                _to_float(r.get("return_on_assets")),
                _to_float(r.get("dividends_yield_current")),
                _to_float(r.get("Perf.1M")),
                perf_y,
                avg_mo,
                _to_float(r.get("Perf.6M")),
                _to_float(r.get("average_volume_10d_calc")),
                _to_float(r.get("net_income_ttm")),
                _to_float(r.get("total_debt")),
                _to_float(r.get("net_margin")),
                _to_float(r.get("current_ratio")),
                round(r.get("_score_pe", 0), 1),
                round(r.get("_score_roe", 0), 1),
                round(r.get("_score_div", 0), 1),
                round(r.get("_score_mom", 0), 1),
                round(r.get("_score_mom_m", 0), 1),
                round(r.get("_score_liq", 0), 1),
                round(r.get("_total", 0), 2),
            ])


# --------------------------------------------------------------------------
# Notifications (email / Telegram / Discord)
# --------------------------------------------------------------------------

def load_notify_config(path=None):
    """Load notify_config.json; create a 0600 template on first use."""
    path = path or DEFAULT_NOTIFY_CONFIG
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(NOTIFY_TEMPLATE, f, indent=2)
            f.write("\n")
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        sys.stderr.write("[notify] created template config: %s (fill in credentials)\n" % path)
        return json.loads(json.dumps(NOTIFY_TEMPLATE))
    with open(path, encoding="utf-8") as f:
        loaded = json.load(f)
    cfg = json.loads(json.dumps(NOTIFY_TEMPLATE))
    for section in ("email", "telegram", "discord"):
        if isinstance(loaded.get(section), dict):
            cfg[section].update(loaded[section])
    return cfg


def channel_is_configured(name, cfg):
    section = cfg.get(name) or {}
    if name == "email":
        to = section.get("to") or []
        if isinstance(to, str):
            to = [to]
        return bool(str(section.get("username") or "").strip()
                    and str(section.get("password") or "").strip()
                    and [t for t in to if str(t).strip()])
    if name == "telegram":
        return bool(str(section.get("bot_token") or "").strip()
                    and str(section.get("chat_id") or "").strip())
    if name == "discord":
        return bool(str(section.get("webhook_url") or "").strip())
    return False


def _split_text(text, limit):
    """Split text into <= limit-character chunks, preferring line boundaries."""
    if len(text) <= limit:
        return [text]
    chunks = []
    remaining = text
    while len(remaining) > limit:
        cut = remaining.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(remaining[:cut])
        remaining = remaining[cut:].lstrip("\n")
    if remaining:
        chunks.append(remaining)
    return chunks


def _encode_multipart(fields, files):
    """Build a multipart/form-data body.

    fields: [(name, value)]; files: [(name, filename, content_type, data)].
    Returns (body_bytes, content_type_header).
    """
    boundary = "----PSXScannerBoundary%d" % int(time.time() * 1000)
    parts = []
    for name, value in fields:
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                      % (boundary, name, value)).encode("utf-8"))
    for name, filename, ctype, data in files:
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n"
                      % (boundary, name, filename, ctype)).encode("utf-8"))
        parts.append(data)
        parts.append(b"\r\n")
    parts.append(("--%s--\r\n" % boundary).encode("utf-8"))
    return b"".join(parts), "multipart/form-data; boundary=%s" % boundary


def send_email(cfg, subject, body, attachment_path=None):
    to_list = cfg.get("to") or []
    if isinstance(to_list, str):
        to_list = [to_list]
    to_list = [str(t).strip() for t in to_list if str(t).strip()]
    if not to_list:
        raise RuntimeError("email: no recipients configured")
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = str(cfg.get("from") or cfg.get("username") or "").strip()
    msg["To"] = ", ".join(to_list)
    msg.set_content(body)
    if attachment_path and cfg.get("attach_csv", True) and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            msg.add_attachment(f.read(), maintype="text", subtype="csv",
                                filename=os.path.basename(attachment_path))
    host = str(cfg.get("smtp_host") or "").strip()
    port = int(cfg.get("smtp_port") or 465)
    security = str(cfg.get("security") or "ssl").lower()
    user = str(cfg.get("username") or "").strip()
    password = str(cfg.get("password") or "")
    if security == "ssl":
        with smtplib.SMTP_SSL(host, port, timeout=REQUEST_TIMEOUT) as server:
            if user and password:
                server.login(user, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=REQUEST_TIMEOUT) as server:
            if security == "starttls":
                server.starttls(context=ssl.create_default_context())
            if user and password:
                server.login(user, password)
            server.send_message(msg)


def send_telegram(cfg, text, document_path=None):
    token = str(cfg.get("bot_token") or "").strip()
    chat_id = str(cfg.get("chat_id") or "").strip()
    if not token or not chat_id:
        raise RuntimeError("telegram: bot_token and chat_id required")
    url = "https://api.telegram.org/bot%s/sendMessage" % token
    for chunk in _split_text(text, 3900):
        payload = json.dumps({"chat_id": chat_id, "text": chunk}).encode("utf-8")
        req = urllib.request.Request(url, data=payload,
                                     headers={"Content-Type": "application/json",
                                              "User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        if not out.get("ok"):
            raise RuntimeError("Telegram API error: %s" % out.get("description"))
    if document_path and cfg.get("send_document") and os.path.exists(document_path):
        _telegram_send_document(cfg, document_path)


def _telegram_send_document(cfg, path):
    url = "https://api.telegram.org/bot%s/sendDocument" % str(cfg["bot_token"]).strip()
    with open(path, "rb") as f:
        data = f.read()
    body, ctype = _encode_multipart(
        [("chat_id", str(cfg["chat_id"]).strip())],
        [("document", os.path.basename(path), "text/csv", data)])
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": ctype, "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
        out = json.loads(resp.read().decode("utf-8"))
    if not out.get("ok"):
        raise RuntimeError("Telegram sendDocument error: %s" % out.get("description"))


def send_discord(cfg, text, file_path=None):
    url = str(cfg.get("webhook_url") or "").strip()
    if not url:
        raise RuntimeError("discord: webhook_url required")
    chunks = _split_text(text, 1990)
    for i, chunk in enumerate(chunks):
        if i == 0 and file_path and cfg.get("send_file") and os.path.exists(file_path):
            with open(file_path, "rb") as f:
                data = f.read()
            body, ctype = _encode_multipart(
                [("payload_json", json.dumps({"content": chunk}))],
                [("files[0]", os.path.basename(file_path), "text/csv", data)])
            req = urllib.request.Request(url, data=body,
                                         headers={"Content-Type": ctype, "User-Agent": USER_AGENT})
        else:
            payload = json.dumps({"content": chunk}).encode("utf-8")
            req = urllib.request.Request(url, data=payload,
                                         headers={"Content-Type": "application/json",
                                                  "User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            resp.read()


def run_notifications(spec, cfg_path, subject, body, attachment_path):
    """Send the report via the requested channels; returns 0 if all succeeded."""
    cfg = load_notify_config(cfg_path)
    channels = []
    for part in [p.strip().lower() for p in spec.split(",") if p.strip()]:
        if part == "all":
            configured = [c for c in ("email", "telegram", "discord")
                          if channel_is_configured(c, cfg)]
            if not configured:
                sys.stderr.write("[notify][error] 'all' requested but no channels are "
                                 "configured — fill in %s\n"
                                 % (cfg_path or DEFAULT_NOTIFY_CONFIG))
                return 1
            channels.extend(c for c in configured if c not in channels)
        elif part in ("email", "telegram", "discord"):
            if channel_is_configured(part, cfg):
                if part not in channels:
                    channels.append(part)
            else:
                sys.stderr.write("[notify][error] channel '%s' requested but not "
                                 "configured (see %s)\n"
                                 % (part, cfg_path or DEFAULT_NOTIFY_CONFIG))
        else:
            sys.stderr.write("[notify][error] unknown channel '%s' "
                             "(valid: email, telegram, discord, all)\n" % part)
    if not channels:
        return 1
    failures = 0
    for ch in channels:
        try:
            if ch == "email":
                send_email(cfg["email"], subject, body, attachment_path)
            elif ch == "telegram":
                send_telegram(cfg["telegram"], body, attachment_path)
            elif ch == "discord":
                send_discord(cfg["discord"], body, attachment_path)
            sys.stderr.write("[notify] %s: sent OK\n" % ch)
        except Exception as e:
            failures += 1
            sys.stderr.write("[notify][error] %s failed: %s\n" % (ch, e))
    return 1 if failures else 0


def build_report_text(entry_rows, exit_rows, scope, weights, total_scored):
    """Plain-text monthly report (used for all notification channels)."""
    parts = []
    parts.append("PSX INVESTMENT SCANNER — MONTHLY REPORT")
    parts.append("Generated: %s" % time.strftime("%Y-%m-%d %H:%M:%S %Z"))
    parts.append("Scope: %s | %d candidates scored" % (scope, total_scored))
    parts.append("")
    header, lines = entry_table_lines(entry_rows)
    parts.append("PSX_Entry_Stocks — top %d investment options:" % len(entry_rows))
    parts.append(_grid_text(header, lines))
    if exit_rows:
        header, lines = exit_table_lines(exit_rows)
        parts.append("")
        parts.append("PSX_Exit_Stocks — %d weakest candidates (avoid / consider exiting):"
                     % len(exit_rows))
        parts.append(_grid_text(header, lines))
    parts.append("")
    parts.append("Weights: " + ", ".join(
        "%s=%.2f" % (k, v / sum(weights.values()))
        for k, v in sorted(weights.items(), key=lambda kv: -kv[1])))
    parts.append("")
    parts.append("DISCLAIMER: informational only — NOT financial advice. "
                 "PSX carries currency, political and liquidity risks. "
                 "Consult a SECP-licensed adviser before investing.")
    return "\n".join(parts)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def parse_weights(spec, strategy=None):
    """Parse weight specification. If strategy is given, use that preset as base."""
    if strategy:
        if strategy not in STRATEGY_PRESETS:
            raise SystemExit("Unknown strategy '%s'. Use one of: %s"
                             % (strategy, ", ".join(sorted(STRATEGY_PRESETS))))
        weights = dict(STRATEGY_PRESETS[strategy])
    else:
        weights = dict(DEFAULT_WEIGHTS)
    
    if not spec:
        return weights
    
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise SystemExit("Bad --weights entry '%s' (expected key=value)" % part)
        k, v = part.split("=", 1)
        k, v = k.strip().lower(), v.strip()
        if k not in weights:
            raise SystemExit("Unknown weight key '%s'. Use one of: %s"
                             % (k, ", ".join(sorted(weights))))
        try:
            weights[k] = float(v)
        except ValueError:
            raise SystemExit("Weight for '%s' must be a number" % k)
    if sum(weights.values()) <= 0:
        raise SystemExit("Weights must sum to a positive value")
    return weights


def main():
    p = argparse.ArgumentParser(
        description="Search the Pakistan Stock Exchange (PSX) for the top N "
                    "best investment options using live fundamentals.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--top", type=int, default=MIN_RECOMMENDATIONS, metavar="N",
                   help="number of entry stocks to show (policy-clamped to %d-%d)"
                        % (MIN_RECOMMENDATIONS, MAX_RECOMMENDATIONS))
    p.add_argument("--exit-top", type=int, default=0, metavar="N",
                   help="also print the N weakest candidates as PSX_Exit_Stocks "
                        "(policy-clamped to %d-%d)" % (MIN_RECOMMENDATIONS, MAX_RECOMMENDATIONS))
    p.add_argument("--tickers", type=str, default=None, metavar="LIST",
                   help="comma-separated PSX symbols to analyse "
                        "(e.g. HBL,UBL,OGDC). Omit to scan the whole market.")
    p.add_argument("--sector", type=str, default=None, metavar="TEXT",
                   help="keep only companies whose sector/industry/description "
                        "contains this text (case-insensitive)")
    p.add_argument("--min-mcap", type=float, default=1e9, metavar="PKR",
                   help="minimum market capitalisation filter (PKR)")
    p.add_argument("--min-volume", type=float, default=10000, metavar="SHARES",
                   help="minimum 10-day average daily volume filter")
    p.add_argument("--strategy", type=str, default=None, metavar="NAME",
                   help="use a predefined strategy preset: balanced (30%% value, 30%% quality, "
                        "25%% momentum, 15%% yield) or defensive (30%% value, 25%% quality, "
                        "15%% momentum, 30%% yield)")
    p.add_argument("--weights", type=str, default=None, metavar="SPEC",
                   help="factor weights, e.g. 'pe=0.4,roe=0.2,div=0.2,mom=0.1,"
                        "liq=0.1' (keys: pe, roe, div, mom, liq)")
    p.add_argument("--export", type=str, default=None, metavar="FILE.csv",
                   help="write all scored candidates to a CSV file")
    p.add_argument("--json", action="store_true",
                   help="print results as JSON instead of a table")
    p.add_argument("--all", action="store_true",
                   help="show every candidate that passes the filters, not just top N")
    p.add_argument("--timeout", type=float, default=REQUEST_TIMEOUT,
                   help="HTTP timeout in seconds")
    p.add_argument("--notify", type=str, default=None, metavar="SPEC",
                   help="send the report via notification channels: email, "
                        "telegram, discord (comma-separated, or 'all')")
    p.add_argument("--notify-config", type=str, default=None, metavar="FILE",
                   help="notification config JSON (default: notify_config.json "
                        "next to this script)")
    p.add_argument("--shariah", action=argparse.BooleanOptionalAction, default=True,
                   help="restrict the investment list to Shariah-compliant stocks "
                        "(business + financial screens; use --no-shariah to disable)")
    args = p.parse_args()

    weights = parse_weights(args.weights, strategy=args.strategy)

    # ---- fetch -------------------------------------------------------
    tickers = None
    if args.tickers:
        tickers = []
        for t in args.tickers.split(","):
            t = t.strip().upper()
            if not t:
                continue
            tickers.append(t if t.startswith(EXCHANGE_PREFIX + ":")
                            else "%s:%s" % (EXCHANGE_PREFIX, t))
        if not tickers:
            raise SystemExit("--tickers was empty")

    sys.stderr.write("[info] fetching PSX data from TradingView scanner...\n")
    try:
        rows = scan(tickers=tickers)
    except Exception as e:
        sys.stderr.write("[error] %s\n" % e)
        sys.exit(2)

    if not rows:
        sys.stderr.write("[error] no data returned for the given symbols\n")
        sys.exit(3)

    sys.stderr.write("[info] received %d instruments\n" % len(rows))

    # ---- shariah screen ------------------------------------------------
    if args.shariah:
        before_shariah = len(rows)
        rows = [r for r in rows if shariah_ok(r)]
        sys.stderr.write("[info] shariah screen: %d -> %d instruments\n"
                         % (before_shariah, len(rows)))

    # ---- filter + score ------------------------------------------------
    before = len(rows)
    rows = filter_rows(rows, args.min_mcap, args.min_volume,
                       sector=args.sector, only_common=True)
    if not rows:
        sys.stderr.write("[error] all instruments were filtered out — try "
                         "lowering --min-mcap / --min-volume\n")
        sys.exit(4)
    sys.stderr.write("[info] %d after filters (%d dropped)\n"
                     % (len(rows), before - len(rows)))

    rows = score_rows(rows, weights)
    if not args.all and len(rows) < MIN_RECOMMENDATIONS:
        sys.stderr.write("[warn] only %d candidates passed the filters — the "
                         "%d-stock minimum cannot be met\n"
                         % (len(rows), MIN_RECOMMENDATIONS))
    shown = rows if args.all else rows[:clamp_rec_count(max(1, args.top), "--top")]
    exit_rows = []
    if args.exit_top > 0:
        exit_rows = rows[-clamp_rec_count(args.exit_top, "--exit-top"):][::-1]

    # ---- output ---------------------------------------------------------
    if tickers:
        scope = "user-specified symbols"
    elif args.sector:
        scope = "sector filter: '%s'" % args.sector
    else:
        scope = "whole PSX market"
    if args.json:
        out = [{
            "rank": i,
            "symbol": r.get("_symbol"),
            "company": r.get("description") or r.get("name"),
            "sector": r.get("sector"),
            "price": _to_float(r.get("close")),
            "market_cap_pkr": _to_float(r.get("market_cap_basic")),
            "pe_ttm": _to_float(r.get("price_earnings_ttm")),
            "roe_pct": _to_float(r.get("return_on_equity")),
            "dividend_yield_pct": _to_float(r.get("dividends_yield_current")),
            "perf_1m_pct": _to_float(r.get("Perf.1M")),
            "perf_1y_pct": _to_float(r.get("Perf.Y")),
            "avg_monthly_gain_pct": _avg_monthly_gain(_to_float(r.get("Perf.Y"))),
            "factor_scores": {
                "value": round(r.get("_score_pe", 0), 1),
                "quality": round(r.get("_score_roe", 0), 1),
                "income": round(r.get("_score_div", 0), 1),
                "momentum": round(r.get("_score_mom", 0), 1),
                "momentum_monthly": round(r.get("_score_mom_m", 0), 1),
                "liquidity": round(r.get("_score_liq", 0), 1),
            },
            "total_score": round(r.get("_total", 0), 2),
        } for i, r in enumerate(shown, 1)]
        exit_out = [{
            "rank": i,
            "symbol": r.get("_symbol"),
            "company": r.get("description") or r.get("name"),
            "sector": r.get("sector"),
            "price": _to_float(r.get("close")),
            "market_cap_pkr": _to_float(r.get("market_cap_basic")),
            "pe_ttm": _to_float(r.get("price_earnings_ttm")),
            "roe_pct": _to_float(r.get("return_on_equity")),
            "dividend_yield_pct": _to_float(r.get("dividends_yield_current")),
            "perf_1m_pct": _to_float(r.get("Perf.1M")),
            "perf_1y_pct": _to_float(r.get("Perf.Y")),
            "avg_monthly_gain_pct": _avg_monthly_gain(_to_float(r.get("Perf.Y"))),
            "exit_reasons": exit_reasons(r),
            "total_score": round(r.get("_total", 0), 2),
        } for i, r in enumerate(exit_rows, 1)]
        print(json.dumps({"entry_stocks": out, "exit_stocks": exit_out},
                         indent=2, ensure_ascii=False))
    else:
        print_table(shown,
                    title="PSX_Entry_Stocks — %d INVESTMENT OPTIONS — %s (%d candidates scored)"
                          % (len(shown), scope, len(rows)))
        print_factor_breakdown(shown, len(shown))
        if exit_rows:
            print_exit_table(exit_rows, len(rows))

        print("\nWeights used: " + ", ".join(
            "%s=%.2f" % (k, v / sum(weights.values()))
            for k, v in sorted(weights.items(), key=lambda kv: -kv[1])))
        print("\nDISCLAIMER: This tool is for informational purposes only and "
              "is NOT financial advice. Past performance does not guarantee "
              "future results. The Pakistan equity market carries currency, "
              "political and liquidity risks. Always do your own research or "
              "consult a SECP-licensed adviser before investing.")

    if args.export:
        export_csv(rows, args.export)
        sys.stderr.write("[info] full scored list exported to %s\n" % args.export)

    if args.notify:
        subject = "PSX Monthly Report — %s Entry/Exit Recommendations" % time.strftime("%Y-%m")
        body = build_report_text(shown, exit_rows, scope, weights, len(rows))
        rc = run_notifications(args.notify, args.notify_config, subject, body,
                               args.export)
        if rc:
            sys.exit(rc)


if __name__ == "__main__":
    main()