"""CLI entry point: fetch data, analyse, and generate reports."""

import argparse
import logging
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.settings import KMI30_TICKERS, TOP_N, OUTPUT_DIR, MIN_EXPECTED_RETURN, RECOMMENDED_PORTFOLIO
from src.data_fetcher import default_universe, fetch_all
from src.analysis import rank_stocks
from src.report import write_reports
from src.fund_holdings import annotate_with_fund_holdings
from src.tags import annotate_with_tags

logger = logging.getLogger("psx_analysis")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="PSX shariah-compliant stock screening pipeline."
    )
    parser.add_argument(
        "--tickers",
        nargs="+",
        default=None,
        help="Analyse only these tickers.",
    )
    parser.add_argument(
        "--universe",
        choices=("shariah", "kmi30"),
        default="shariah",
        help="Ticker universe: 'shariah' (default, data/shariah_compliant_stocks.tsv "
        "plus KMI 30) or 'kmi30'.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=TOP_N,
        help=f"Number of top stocks to report (default {TOP_N}).",
    )
    parser.add_argument(
        "--min-return",
        type=float,
        default=None,
        help=f"Minimum expected return percentage (default: no filter).",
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
    parser.add_argument(
        "--equity",
        type=float,
        default=None,
        help="Total equity amount for asset allocation (e.g., 40000000 for 40 million).",
    )
    parser.add_argument(
        "--allocation",
        type=float,
        default=None,
        help="Percentage of equity to allocate to these stocks (0-100, default 100).",
    )
    parser.add_argument(
        "--portfolio",
        action="store_true",
        help="Use the recommended 18-stock portfolio with fixed target allocation weights.",
    )
    args, _ = parser.parse_known_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.tickers:
        tickers = args.tickers
    elif args.universe == "kmi30":
        tickers = KMI30_TICKERS
    else:
        tickers = default_universe()
    logger.info("Fetching data for %d tickers…", len(tickers))
    records = fetch_all(tickers)
    if not records:
        logger.error("No real figures for any of these tickers, so there is nothing to rank.")
        return 1

    logger.info("Analysing and ranking…")
    ranked = rank_stocks(records, top_n=len(records), min_return=args.min_return)

    logger.info("Annotating with fund holdings data…")
    ranked = annotate_with_fund_holdings(ranked)

    logger.info("Annotating with qualitative tags…")
    ranked = annotate_with_tags(ranked)

    # When --portfolio is set, filter to the recommended 18 tickers and use
    # fixed target allocation weights instead of score-proportional ones.
    target_weights = None
    if args.portfolio:
        portfolio_tickers = set(RECOMMENDED_PORTFOLIO.keys())
        ranked = [r for r in ranked if r["ticker"] in portfolio_tickers]
        target_weights = RECOMMENDED_PORTFOLIO
        logger.info("Using recommended portfolio: %d tickers with fixed target weights.", len(ranked))

    logger.info("Writing top-%d reports…", args.top)
    paths = write_reports(
        ranked,
        output_dir=args.output_dir,
        top_n=args.top,
        equity=args.equity,
        allocation_pct=args.allocation,
        target_weights=target_weights,
    )

    # Print the markdown report to stdout for immediate visibility
    from src.report import generate_markdown
    print()
    print(generate_markdown(ranked, args.top, equity=args.equity, allocation_pct=args.allocation,
                            target_weights=target_weights))
    print(f"\nReports saved to: {paths['markdown']}, {paths['html']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
