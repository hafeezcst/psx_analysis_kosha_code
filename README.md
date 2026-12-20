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
