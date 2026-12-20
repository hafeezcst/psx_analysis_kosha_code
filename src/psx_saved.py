"""Read prices from PSX pages the user saved in a browser.

Put the saved files in data/psx/. Two pages are understood:
- the Stock Screener (https://dps.psx.com.pk/screener), with every stock;
- one company's page (https://dps.psx.com.pk/company/SYMBOL).

Nothing is downloaded here: PSX's terms do not allow automated tools on the
site without written permission. The data/ folder is not committed.
"""

import html
import logging
import os
import plistlib
import re
from datetime import datetime

logger = logging.getLogger(__name__)

SAVED_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "psx"
)
# The screener lists hundreds of stocks. A browser that saves the page as it is
# shown on screen keeps only the first 25 rows.
FULL_SCREENER_ROWS = 200

_DATE = r"([A-Z][a-z]{2} \d{1,2}, \d{4} \d{1,2}:\d{2} [AP]M)"


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _price(text: str):
    """'7,174.29' or 'Rs.12.34' to float; None when there is no positive number."""
    match = re.search(r"\d[\d,]*(?:\.\d+)?", text)
    value = float(match.group().replace(",", "")) if match else 0.0
    return value or None


def _date(text: str):
    return datetime.strptime(text, "%b %d, %Y %I:%M %p")


def _read(path: str) -> str:
    with open(path, "rb") as f:
        raw = f.read()
    if path.lower().endswith(".webarchive"):  # Safari's default format
        raw = plistlib.loads(raw)["WebMainResource"]["WebResourceData"]
    return raw.decode("utf-8", errors="replace")


def parse_page(page: str) -> dict:
    """Return {"kind", "time", "prices": {ticker: price}} for a saved PSX page."""
    company = re.search(r"<title>\s*([A-Z0-9-]+) - Stock quote for", page)
    if company:
        close = re.search(r'class="quote__close"[^>]*>(.*?)</div>', page, re.S)
        time = re.search(r"As of (?:[A-Z][a-z]{2}, )?" + _DATE, page)
        price = _price(_text(close.group(1))) if close else None
        if not price or not time:
            raise ValueError("no price or date on this company page")
        return {"kind": "company", "time": _date(time.group(1)), "prices": {company.group(1): price}}

    table = re.search(r'<table[^>]*id="screenerTable".*?</table>', page, re.S)
    if not table:
        raise ValueError("not a PSX Stock Screener or company page")
    names, prices = [], {}
    for row in re.findall(r"<tr.*?</tr>", table.group(), re.S):
        cells = [_text(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S)]
        if not names:
            names = [c.upper() for c in cells]
            if "SYMBOL" not in names or "PRICE" not in names:
                raise ValueError("the screener table has no SYMBOL and PRICE columns")
        elif len(cells) == len(names):
            price = _price(cells[names.index("PRICE")])
            if price:
                prices[cells[names.index("SYMBOL")].upper()] = price
    time = re.search(r"topbar__status__label[^>]*>\s*" + _DATE, page)
    if not prices or not time:
        raise ValueError("no prices or date on this screener page")
    return {"kind": "screener", "time": _date(time.group(1)), "prices": prices}


def load_saved_prices(folder: str = None) -> dict:
    """Return {ticker: (price, time, kind)} from every saved page, newest page first."""
    folder = folder or SAVED_DIR
    pages = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.lower().endswith((".html", ".htm", ".webarchive")):
            continue
        try:
            page = parse_page(_read(os.path.join(folder, name)))
        except Exception as exc:
            logger.warning("Saved PSX page %s was not used (%s).", name, exc)
            continue
        if page["kind"] == "screener" and len(page["prices"]) < FULL_SCREENER_ROWS:
            logger.warning(
                "Saved PSX page %s has only %d stocks. Save it again as 'Webpage, HTML Only' to get them all.",
                name, len(page["prices"]),
            )
        pages.append(page)
    found = {}
    for page in sorted(pages, key=lambda p: p["time"]):
        for ticker, price in page["prices"].items():
            found[ticker] = (price, page["time"], page["kind"])
    return found


def apply_saved_prices(records: list, folder: str = None) -> list:
    """Put the saved PSX prices into the records.

    Earnings have not changed, so P/E moves with the price and dividend yield
    against it. Live figures are left alone.
    """
    saved = load_saved_prices(folder)
    if not saved:
        return records
    without = []
    for record in records:
        if record["source"] == "live_api":
            continue
        if record["ticker"] not in saved:
            without.append(record["ticker"])
            continue
        price, time, kind = saved[record["ticker"]]
        old = record["price"]
        if old and price != old:
            if record["pe"] != 99.0:  # 99.0 means there is no P/E
                record["pe"] = round(record["pe"] * price / old, 2)
            if record.get("dividend_yield_pct"):
                record["dividend_yield_pct"] = round(record["dividend_yield_pct"] * old / price, 2)
        record["price"] = price
        # The screener shows when it was opened, a company page when it last traded.
        record["price_time"] = time
    if without:
        logger.warning(
            "No saved PSX price for %d of %d stocks, so they keep the price in the stock file: %s",
            len(without), len(records), ", ".join(without),
        )
    return records


def describe_prices(records: list) -> str:
    """One line for the report saying where the prices come from."""
    times = [r["price_time"] for r in records if r.get("price_time")]
    if not times:
        return ""
    first, last = (t.strftime("%d %b %Y %H:%M") for t in (min(times), max(times)))
    when = last if first == last else f"{first} to {last}"
    return f"Prices: saved PSX pages, {when} ({len(times)} of {len(records)} stocks)"
