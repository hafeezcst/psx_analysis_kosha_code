"""Entry point: load config -> fetch -> analyze -> rank -> write report."""

from __future__ import annotations

import argparse
import logging
import os
import sys

import pandas as pd
import yaml

import analyzer
import data_fetcher

logger = logging.getLogger("psx_analysis")


def load_config(path: str) -> dict:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Config file not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def build_report(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    weights = config.get("weights", {})
    scored = analyzer.compute_scores(df, weights)
    top_n = config.get("output", {}).get("top_n")
    return analyzer.rank(scored, top_n)


def write_report(df: pd.DataFrame, path: str) -> None:
    df.to_csv(path, index=False)
    logger.info("Report written to %s (%d rows)", path, len(df))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="PSX stock analysis and ranking.")
    parser.add_argument("-c", "--config", default="config.yaml",
                        help="Path to config.yaml (default: config.yaml)")
    parser.add_argument("-o", "--output", default=None,
                        help="Override report output path")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="Enable debug logging")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    try:
        config = load_config(args.config)
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 1

    # Load .env if python-dotenv is available (optional).
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    df = data_fetcher.fetch_stock_list(config)
    if df.empty:
        logger.error("No stock data fetched; nothing to analyse.")
        return 1

    report = build_report(df, config)

    print(report.to_string(index=False))

    out_path = args.output or config.get("output", {}).get("report_file", "report.csv")
    write_report(report, out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
