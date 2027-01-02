# psx_analysis_kosha_code
## Newer prices from PSX

The app does not fetch prices from the PSX site, because its terms do not allow
automated tools without written permission. It reads pages you saved yourself:

1. Open <https://dps.psx.com.pk/screener> in your browser.
2. Save the page as **Webpage, HTML Only** (Chrome, Edge) or as a **Web Archive**
   or **Page Source** (Safari). "Webpage, Complete" may keep only the first 25 stocks.
3. Put the file in `data/psx/` and run `python3 -m src.main --top 50`.

A single company's page (`https://dps.psx.com.pk/company/SYMBOL`) works too. With
several files, the newest price of each stock is used. The report says when the
prices are from.

Saved pages are for your own use: `data/` is ignored by Git. Do not commit them
to a public repository.

## Live PSX Investment Scanner

A standalone scanner that fetches live PSX fundamentals from TradingView's public
scanner endpoint (no API key required) and ranks stocks using multi-factor scoring:
Value (P/E), Quality (ROE), Income (dividend yield), Momentum (1-year performance),
and Liquidity (market cap + volume).

Run it directly:

```bash
python3 src/psx_investment_scanner.py --top 25
python3 src/psx_investment_scanner.py --exit-top 20
python3 src/psx_investment_scanner.py --tickers HBL,UBL,OGDC
python3 src/psx_investment_scanner.py --sector bank
python3 src/psx_investment_scanner.py --export picks.csv
python3 src/psx_investment_scanner.py --weights pe=0.4,div=0.3,roe=0.1,mom=0.1,liq=0.1
python3 src/psx_investment_scanner.py --notify all
python3 src/psx_investment_scanner.py --no-shariah
python3 src/psx_investment_scanner.py --json
```

The scanner uses only the Python standard library (no pip installs needed).
Shariah screening is enabled by default; use `--no-shariah` to disable it.
Recommendation lists are clamped to 20–25 stocks per user policy.
