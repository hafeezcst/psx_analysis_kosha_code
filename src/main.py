"""CLI entry point: fetch data, analyse, and generate reports."""

import argparse
import logging
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.settings import KSE100_TICKERS, SHARIAH_COMPLIANT_TICKERS, TOP_N, OUTPUT_DIR
from src.data_fetcher import fetch_all
from src.analysis import rank_stocks
from src.report import write_reports

logger = logging.getLogger("psx_analysis")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="KSE 100 fundamental screening pipeline."
    )
    parser.add_argument(
        "--universe",
        choices=("kse100", "shariah"),
        default="kse100",
        help=(
            "Ticker universe: 'kse100' (default) or 'shariah' for the SCSTRade "
            "Shariah Compliant Stocks page (sectorid=-112)."
        ),
    )
    parser.add_argument(
        "--tickers",
        nargs="+",
        default=None,
        help="Override the default KSE 100 ticker list.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=TOP_N,
        help=f"Number of top stocks to report (default {TOP_N}).",
    )
    parser.add_argument(
        "--output-dir",
        default=OUTPUT_DIR,
        help=f"Directory for report files (default {OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.universe == "shariah":
        tickers = SHARIAH_COMPLIANT_TICKERS
        universe_label = "Shariah Compliant Stocks (sectorid=-112)"
    else:
        tickers = args.tickers or KSE100_TICKERS
        universe_label = "KSE 100 Index (sectorid=-1)"
    logger.info("Fetching data for %d tickers…", len(tickers))
    records = fetch_all(tickers, universe=args.universe)

    logger.info("Analysing and ranking…")
    ranked = rank_stocks(records)

    logger.info("Writing top-%d reports…", args.top)
    paths = write_reports(
        ranked, output_dir=args.output_dir, top_n=args.top, universe=universe_label
    )

    # Print the markdown report to stdout for immediate visibility
    from src.report import generate_markdown
    print()
    print(generate_markdown(ranked, args.top, universe=universe_label))
    print(f"\nReports saved to: {paths['markdown']}, {paths['html']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
