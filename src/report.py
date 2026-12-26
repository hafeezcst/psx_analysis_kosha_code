"""Generate top-N recommendation reports in Markdown and HTML."""

import logging
import os
import html

import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import TOP_N, OUTPUT_DIR, KMI30_TICKERS, PORTFOLIO_SECTORS
from src.psx_saved import describe_prices
from src.fund_holdings import load_fund_holdings
from src.tags import load_tags

logger = logging.getLogger(__name__)


def _is_kmi30(ticker: str) -> bool:
    """Check if ticker is in KMI30 index."""
    return ticker in KMI30_TICKERS


def _compute_sector_allocation(allocations: list) -> dict:
    """Compute sector-level allocation from individual stock allocations."""
    sector_totals = {}
    for alloc in allocations:
        ticker = alloc["ticker"]
        sector = PORTFOLIO_SECTORS.get(ticker, "Other")
        if sector not in sector_totals:
            sector_totals[sector] = {"amount": 0.0, "pct": 0.0, "count": 0}
        sector_totals[sector]["amount"] += alloc["allocation_amount"]
        sector_totals[sector]["pct"] += alloc["allocation_pct"]
        sector_totals[sector]["count"] += 1
    return sector_totals


def _validate_weights(target_weights: dict) -> tuple:
    """Validate that portfolio weights sum to 100%. Returns (is_valid, total, message)."""
    if not target_weights:
        return True, 100.0, ""
    total = sum(target_weights.values())
    if abs(total - 100.0) > 0.01:
        return False, total, f"Portfolio weights sum to {total:.2f}%, not 100%"
    return True, total, ""


def _rationale(stock: dict) -> str:
    """Build a short human-readable rationale string."""
    parts = []
    if stock["score_pe"] >= 0.7:
        parts.append(f"low PE ({stock['pe']})")
    if stock["score_peg"] >= 0.7:
        parts.append(f"attractive PEG ({stock['peg']})")
    if stock["score_roe"] >= 0.7:
        parts.append(f"strong ROE ({stock['roe_pct']}%)")
    if stock["score_debt"] >= 0.7:
        parts.append(f"conservative leverage (D/E {stock['debt_to_equity']})")
    if not parts:
        parts.append("balanced fundamentals")
    return ", ".join(parts)


def _compute_allocation(top: list, equity: float, allocation_pct: float = 100.0,
                        target_weights: dict = None) -> list:
    """Compute asset allocation for each stock based on equity amount and allocation percentage.

    Returns a list of dicts with ticker, allocation_amount, allocation_pct, and shares.
    If target_weights is provided, uses those fixed percentages; otherwise allocates
    proportional to composite score.
    """
    if not equity or equity <= 0:
        return []

    # Amount to allocate (equity * allocation_pct / 100)
    amount_to_allocate = equity * (allocation_pct / 100.0)

    allocations = []
    if target_weights:
        # Use fixed target weights (must sum to 100)
        for s in top:
            ticker = s["ticker"]
            weight_pct = target_weights.get(ticker, 0.0)
            if weight_pct <= 0:
                continue
            alloc_amount = amount_to_allocate * (weight_pct / 100.0)
            alloc_pct = weight_pct
            shares = alloc_amount / s["price"] if s["price"] > 0 else 0
            allocations.append({
                "ticker": ticker,
                "allocation_amount": alloc_amount,
                "allocation_pct": alloc_pct,
                "shares": shares,
                "price": s["price"],
            })
    else:
        # Proportional allocation based on composite score
        total_score = sum(s["composite_score"] for s in top)
        if total_score <= 0:
            return []
        for s in top:
            weight = s["composite_score"] / total_score
            alloc_amount = amount_to_allocate * weight
            alloc_pct = weight * 100.0
            shares = alloc_amount / s["price"] if s["price"] > 0 else 0
            allocations.append({
                "ticker": s["ticker"],
                "allocation_amount": alloc_amount,
                "allocation_pct": alloc_pct,
                "shares": shares,
                "price": s["price"],
            })

    return allocations


def generate_markdown(ranked: list, top_n: int = None, equity: float = None, allocation_pct: float = None,
                      target_weights: dict = None) -> str:
    """Return a Markdown report of the top-N stocks."""
    if top_n is None:
        top_n = TOP_N
    top = ranked[:top_n]
    prices = describe_prices(ranked)

    lines = [
        f"# Shariah-Compliant Top-{top_n} Recommendation Report",
        "",
        f"Universe: {len(ranked)} shariah-compliant and KMI 30 stocks | "
        f"Data source: {top[0]['source'] if top else 'n/a'}"
        + (f" | {prices}" if prices else ""),
        "",
        "| Rank | Ticker | KMI30 | Price | PE | PEG | ROE % | D/E | Earnings Growth % | Projected Return % | Max Return % | Monthly Appreciation % | Score | Rationale |",
        "|------|--------|-------|-------|----|-----|-------|-----|-------------------|-------------------|--------------|------------------------|-------|-----------|",
    ]
    for s in top:
        kmi30_flag = "✓" if _is_kmi30(s['ticker']) else ""
        lines.append(
            f"| {s['rank']} | **{s['ticker']}** | {kmi30_flag} | {s['price']} | {s['pe']} "
            f"| {s['peg']} | {s['roe_pct']} | {s['debt_to_equity']} "
            f"| {s['earnings_growth_rate']} | {s['projected_return']} | {s['max_return_pct']} "
            f"| {s['monthly_appreciation_pct']} | {s['composite_score']} | {_rationale(s)} |"
        )
    
    # Add asset allocation section if equity is provided
    if equity and equity > 0:
        # Validate weights if target_weights is provided
        if target_weights:
            is_valid, total, message = _validate_weights(target_weights)
            if not is_valid:
                logger.warning(message)
        
        allocations = _compute_allocation(top, equity, allocation_pct if allocation_pct else 100.0,
                                          target_weights=target_weights)
        if allocations:
            lines += [
                "",
                "## Asset Allocation",
                "",
                f"Total Equity: {equity:,.2f} PKR | Allocation: {allocation_pct if allocation_pct else 100.0}%",
                "",
                "| Ticker | Sector | Allocation Amount (PKR) | Allocation % | Shares | Price |",
                "|--------|--------|-------------------------|--------------|--------|-------|",
            ]
            for alloc in allocations:
                sector = PORTFOLIO_SECTORS.get(alloc['ticker'], "Other")
                lines.append(
                    f"| **{alloc['ticker']}** | {sector} | {alloc['allocation_amount']:,.2f} "
                    f"| {alloc['allocation_pct']:.2f}% | {alloc['shares']:.0f} | {alloc['price']:.2f} |"
                )
            
            # Add sector allocation summary
            sector_totals = _compute_sector_allocation(allocations)
            lines += [
                "",
                "### Sector Allocation Summary",
                "",
                "| Sector | Total Amount (PKR) | Total % | Stock Count |",
                "|--------|-------------------|---------|-------------|",
            ]
            for sector in sorted(sector_totals.keys()):
                data = sector_totals[sector]
                lines.append(
                    f"| {sector} | {data['amount']:,.2f} | {data['pct']:.2f}% | {data['count']} |"
                )
            
            lines += [
                "",
                f"**Total Allocated:** {sum(a['allocation_amount'] for a in allocations):,.2f} PKR",
                "",
            ]
    
    # Add data quality warnings section
    lines += [
        "",
        "## Data Quality Warnings",
        "",
        "The following data gaps affect the composite scoring system:",
        "",
        "1. **D/E is always 0.0** — The debt-to-equity ratio is hardcoded to 0.0 in all data fetch paths "
        "(src/data_fetcher.py:197,277,300), so the `_score_debt` function gives every stock a perfect 1.0 score. "
        "This means 20% of the composite weight (WEIGHTS['debt'] = 0.20) is non-functional.",
        "",
        "2. **PEG is unreliable** — PEG is computed as P/E / growth_pct, but growth_pct is derived from "
        "(Exp P/E - P/E) / P/E. When Exp P/E is 0 or negative, growth defaults to 0, making PEG = 99.0 "
        "(neutral placeholder). This affects most stocks in the KMI30 snapshot (src/data_fetcher.py:163-174).",
        "",
        "3. **Effective scoring dimensions** — Due to the above gaps, the composite score is effectively driven "
        "only by P/E (25% weight) and ROE (30% weight). The PEG (25%) and D/E (20%) dimensions contribute "
        "little to no differentiation between stocks.",
        "",
    ]

    lines += [
        "",
        "---",
        "*Generated by psx_analysis. Scores are 0-1 composite of PE, PEG, ROE, and debt metrics.*",
        "",
    ]

    # Add fund manager holdings section if data is available
    holdings = load_fund_holdings()
    if holdings:
        lines += [
            "",
            "## Fund Manager Holdings",
            "",
            "The following table shows institutional fund holdings for the top-ranked stocks.",
            "",
            "| Ticker | Fund Name | Fund Manager | Fund Type | Holding % | AUM (M PKR) |",
            "|--------|-----------|--------------|-----------|-----------|-------------|",
        ]
        for s in top:
            ticker = s.get("ticker", "").upper()
            fund_list = holdings.get(ticker, [])
            if fund_list:
                for fh in fund_list:
                    lines.append(
                        f"| **{ticker}** | {fh['fund_name']} | {fh['fund_manager']} "
                        f"| {fh['fund_type']} | {fh['holding_pct']:.2f}% | {fh['aum_m_pkr']:,.2f} |"
                    )
            else:
                lines.append(f"| **{ticker}** | *No fund data available* | — | — | — | — |")
        lines += [""]

    # Add qualitative tags section if data is available
    tags = load_tags()
    if tags:
        lines += [
            "",
            "## Qualitative Tags",
            "",
            "The following table shows qualitative tags assigned to the top-ranked stocks.",
            "",
            "| Ticker | Tags |",
            "|--------|------|",
        ]
        for s in top:
            ticker = s.get("ticker", "").upper()
            tag_list = s.get("tags", [])
            if tag_list:
                lines.append(f"| **{ticker}** | {', '.join(tag_list)} |")
            else:
                lines.append(f"| **{ticker}** | *No tags* |")
        lines += [""]

    return "\n".join(lines)


def generate_html(ranked: list, top_n: int = None, equity: float = None, allocation_pct: float = None,
                  target_weights: dict = None) -> str:
    """Return an HTML report of the top-N stocks."""
    if top_n is None:
        top_n = TOP_N
    top = ranked[:top_n]
    prices = describe_prices(ranked)

    rows = ""
    for s in top:
        kmi30_flag = "✓" if _is_kmi30(s['ticker']) else ""
        rows += (
            f"<tr><td>{s['rank']}</td><td><b>{html.escape(s['ticker'])}</b></td><td>{kmi30_flag}</td>"
            f"<td>{s['price']}</td><td>{s['pe']}</td><td>{s['peg']}</td>"
            f"<td>{s['roe_pct']}</td><td>{s['debt_to_equity']}</td>"
            f"<td>{s['earnings_growth_rate']}</td><td>{s['projected_return']}</td><td>{s['max_return_pct']}</td>"
            f"<td>{s['monthly_appreciation_pct']}</td>"
            f"<td>{s['composite_score']}</td><td>{html.escape(_rationale(s))}</td></tr>\n"
        )

    # Build allocation table if equity is provided
    allocation_section = ""
    if equity and equity > 0:
        # Validate weights if target_weights is provided
        if target_weights:
            is_valid, total, message = _validate_weights(target_weights)
            if not is_valid:
                logger.warning(message)
        
        allocations = _compute_allocation(top, equity, allocation_pct if allocation_pct else 100.0,
                                          target_weights=target_weights)
        if allocations:
            alloc_rows = ""
            for alloc in allocations:
                sector = PORTFOLIO_SECTORS.get(alloc['ticker'], "Other")
                alloc_rows += (
                    f"<tr><td><b>{html.escape(alloc['ticker'])}</b></td>"
                    f"<td>{html.escape(sector)}</td>"
                    f"<td>{alloc['allocation_amount']:,.2f}</td>"
                    f"<td>{alloc['allocation_pct']:.2f}%</td>"
                    f"<td>{alloc['shares']:.0f}</td>"
                    f"<td>{alloc['price']:.2f}</td></tr>\n"
                )
            total_allocated = sum(a['allocation_amount'] for a in allocations)
            
            # Compute sector allocation summary
            sector_totals = _compute_sector_allocation(allocations)
            sector_rows = ""
            for sector in sorted(sector_totals.keys()):
                data = sector_totals[sector]
                sector_rows += (
                    f"<tr><td>{html.escape(sector)}</td>"
                    f"<td>{data['amount']:,.2f}</td>"
                    f"<td>{data['pct']:.2f}%</td>"
                    f"<td>{data['count']}</td></tr>\n"
                )
            
            allocation_section = f"""
<h2>Asset Allocation</h2>
<p>Total Equity: {equity:,.2f} PKR | Allocation: {allocation_pct if allocation_pct else 100.0}%</p>
<table>
<thead><tr><th>Ticker</th><th>Sector</th><th>Allocation Amount (PKR)</th><th>Allocation %</th><th>Shares</th><th>Price</th></tr></thead>
<tbody>
{alloc_rows}</tbody>
</table>
<h3>Sector Allocation Summary</h3>
<table>
<thead><tr><th>Sector</th><th>Total Amount (PKR)</th><th>Total %</th><th>Stock Count</th></tr></thead>
<tbody>
{sector_rows}</tbody>
</table>
<p><strong>Total Allocated:</strong> {total_allocated:,.2f} PKR</p>
"""

    # Build fund holdings section if data is available
    holdings = load_fund_holdings()
    fund_section = ""
    if holdings:
        fund_rows = ""
        for s in top:
            ticker = s.get("ticker", "").upper()
            fund_list = holdings.get(ticker, [])
            if fund_list:
                for fh in fund_list:
                    fund_rows += (
                        f"<tr><td><b>{html.escape(ticker)}</b></td>"
                        f"<td>{html.escape(fh['fund_name'])}</td>"
                        f"<td>{html.escape(fh['fund_manager'])}</td>"
                        f"<td>{html.escape(fh['fund_type'])}</td>"
                        f"<td>{fh['holding_pct']:.2f}%</td>"
                        f"<td>{fh['aum_m_pkr']:,.2f}</td></tr>\n"
                    )
            else:
                fund_rows += (
                    f"<tr><td><b>{html.escape(ticker)}</b></td>"
                    f"<td colspan=\"5\"><em>No fund data available</em></td></tr>\n"
                )
        fund_section = f"""
<h2>Fund Manager Holdings</h2>
<p>The following table shows institutional fund holdings for the top-ranked stocks.</p>
<table>
<thead><tr><th>Ticker</th><th>Fund Name</th><th>Fund Manager</th><th>Fund Type</th><th>Holding %</th><th>AUM (M PKR)</th></tr></thead>
<tbody>
{fund_rows}</tbody>
</table>
"""

    # Build qualitative tags section if data is available
    tags = load_tags()
    tags_section = ""
    if tags:
        tag_rows = ""
        for s in top:
            ticker = s.get("ticker", "").upper()
            tag_list = s.get("tags", [])
            if tag_list:
                tag_rows += (
                    f"<tr><td><b>{html.escape(ticker)}</b></td>"
                    f"<td>{html.escape(', '.join(tag_list))}</td></tr>\n"
                )
            else:
                tag_rows += (
                    f"<tr><td><b>{html.escape(ticker)}</b></td>"
                    f"<td><em>No tags</em></td></tr>\n"
                )
        tags_section = f"""
<h2>Qualitative Tags</h2>
<p>The following table shows qualitative tags assigned to the top-ranked stocks.</p>
<table>
<thead><tr><th>Ticker</th><th>Tags</th></tr></thead>
<tbody>
{tag_rows}</tbody>
</table>
"""

    # Build data quality warnings section
    warnings_section = """
<h2>Data Quality Warnings</h2>
<p>The following data gaps affect the composite scoring system:</p>
<ol>
<li><strong>D/E is always 0.0</strong> — The debt-to-equity ratio is hardcoded to 0.0 in all data fetch paths (src/data_fetcher.py:197,277,300), so the <code>_score_debt</code> function gives every stock a perfect 1.0 score. This means 20% of the composite weight (WEIGHTS['debt'] = 0.20) is non-functional.</li>
<li><strong>PEG is unreliable</strong> — PEG is computed as P/E / growth_pct, but growth_pct is derived from (Exp P/E - P/E) / P/E. When Exp P/E is 0 or negative, growth defaults to 0, making PEG = 99.0 (neutral placeholder). This affects most stocks in the KMI30 snapshot (src/data_fetcher.py:163-174).</li>
<li><strong>Effective scoring dimensions</strong> — Due to the above gaps, the composite score is effectively driven only by P/E (25% weight) and ROE (30% weight). The PEG (25%) and D/E (20%) dimensions contribute little to no differentiation between stocks.</li>
</ol>
"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Shariah-Compliant Top-{top_n} Report</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem;}}
table{{border-collapse:collapse;width:100%;}}
th,td{{border:1px solid #ccc;padding:8px;text-align:left;}}
th{{background:#f4f4f4;}}
tr:nth-child(even){{background:#fafafa;}}
</style></head>
<body>
<h1>Shariah-Compliant Top-{top_n} Recommendation Report</h1>
<p>Universe: {len(ranked)} shariah-compliant and KMI 30 stocks &middot; Data source: {top[0]['source'] if top else 'n/a'}{' &middot; ' + prices if prices else ''}</p>
<table>
<thead><tr><th>Rank</th><th>Ticker</th><th>KMI30</th><th>Price</th><th>PE</th><th>PEG</th><th>ROE %</th><th>D/E</th><th>Earnings Growth %</th><th>Projected Return %</th><th>Max Return %</th><th>Monthly Appreciation %</th><th>Score</th><th>Rationale</th></tr></thead>
<tbody>
{rows}</tbody>
</table>
{allocation_section}
{fund_section}
{tags_section}
{warnings_section}
<p><em>Generated by psx_analysis.</em></p>
</body></html>
"""


def write_reports(ranked: list, output_dir: str = None, top_n: int = None, equity: float = None, allocation_pct: float = None,
                  target_weights: dict = None) -> dict:
    """Write Markdown and HTML reports to disk; return their paths."""
    if output_dir is None:
        output_dir = OUTPUT_DIR
    os.makedirs(output_dir, exist_ok=True)

    md_path = os.path.join(output_dir, "report.md")
    html_path = os.path.join(output_dir, "report.html")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(generate_markdown(ranked, top_n, equity=equity, allocation_pct=allocation_pct,
                                  target_weights=target_weights))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(generate_html(ranked, top_n, equity=equity, allocation_pct=allocation_pct,
                              target_weights=target_weights))

    logger.info("Reports written: %s, %s", md_path, html_path)
    return {"markdown": md_path, "html": html_path}
