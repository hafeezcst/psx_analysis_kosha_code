"""Qualitative tags for PSX-listed stocks.

This module provides the infrastructure for attaching free-form qualitative
labels (tags) to stock records after scoring and ranking. Tags allow filtering
and grouping by investment style or risk profile without altering the numeric
composite score.

The pattern mirrors src/fund_holdings.py:
- A TSV data file provides raw tag assignments.
- A loader function reads the file into a dict.
- An annotation function attaches tags to each ranked record.

Without an external data source, tags must be provided manually in
data/tags.tsv with columns: TICKER, TAG.
"""

import csv
import logging
import os

logger = logging.getLogger(__name__)

TAGS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "tags.tsv",
)

# Starting vocabulary of suggested tags. This is not a closed set; users may
# add custom tags in data/tags.tsv.
TAG_DEFINITIONS = {
    "value": "Low P/E relative to sector; potential value play",
    "growth": "High earnings growth or revenue expansion",
    "dividend": "Consistent dividend payer; income-oriented",
    "low-debt": "Debt-to-equity below 0.5; conservative balance sheet",
    "high-roe": "ROE above 25%; strong capital efficiency",
    "kmi30": "Constituent of the PSX KMI 30 Index",
}


def load_tags(path: str = None) -> dict:
    """Load tag assignments from a TSV file.

    Returns a dict mapping ticker -> list of tag strings.

    If the file does not exist or cannot be read, returns an empty dict.
    """
    path = path or TAGS_FILE
    if not os.path.exists(path):
        logger.info("No tags file found at %s. Tag data unavailable.", path)
        return {}

    tags = {}
    try:
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                ticker = (row.get("TICKER") or "").strip().upper()
                tag = (row.get("TAG") or "").strip()
                if not ticker or not tag:
                    continue
                if ticker not in tags:
                    tags[ticker] = []
                if tag not in tags[ticker]:
                    tags[ticker].append(tag)
    except Exception as exc:
        logger.warning("Could not read tags file %s: %s", path, exc)
        return {}

    if tags:
        logger.info("Loaded tags for %d tickers.", len(tags))
    else:
        logger.info("Tags file is empty.")
    return tags


def annotate_with_tags(ranked: list, tags: dict = None) -> list:
    """Add qualitative tag labels to each ranked stock record.

    Each record gets a new key 'tags' which is a list of strings (possibly
    empty) containing the tag assignments for that ticker.
    """
    if tags is None:
        tags = load_tags()

    if not tags:
        # No tag data available; add empty list to each record for consistency.
        for record in ranked:
            record["tags"] = []
        return ranked

    annotated_count = 0
    for record in ranked:
        ticker = record.get("ticker", "").upper()
        record["tags"] = tags.get(ticker, [])
        if record["tags"]:
            annotated_count += 1

    if annotated_count:
        logger.info("Annotated %d of %d stocks with tags.", annotated_count, len(ranked))
    else:
        logger.info("No tags matched any of the %d ranked stocks.", len(ranked))

    return ranked