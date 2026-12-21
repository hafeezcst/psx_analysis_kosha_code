# Overview

## Universe

The project uses a shariah-compliant universe stored in `data/shariah_compliant_stocks.tsv`. The file header is:

`SYMBOL NAME PRICE EPS ANNUAL EPS LATEST P/E EXP P/E PRICE TO BV ROE ROA DIVIDEND YIELD AVG 52 WEEKS VOL` `data/shariah_compliant_stocks.tsv:1`

The first data row shows the format:

`AABS AL- Abbas Sugar Mills Ltd. 744.37 73.17 31.83 9M 10.17 17.54 1.50 15.13 9.14 6.72 % 408.12` `data/shariah_compliant_stocks.tsv:2`

The loader `load_shariah_stocks` reads this TSV and derives D/E from ROE/ROA and growth from P/E vs EXP P/E:

`def load_shariah_stocks(path: str = None) -> list:` `src/data_fetcher.py:43`

Derivation of debt-to-equity:

`# Derive D/E from ROE and ROA if both are available` `src/data_fetcher.py:63`
`# ROE = ROA * (1 + D/E), so D/E = (ROE / ROA) - 1` `src/data_fetcher.py:64`

Growth derivation:

`# Derive expected return from P/E and EXP P/E` `src/data_fetcher.py:72`
`growth_pct = ((pe - exp_pe) / pe) * 100.0` `src/data_fetcher.py:79`

## KMI 30

KMI 30 constituent tickers are defined in config:

`KMI30_TICKERS = [` `config/settings.py:24`
`    "AIRLINK",` `config/settings.py:25`
`    "ATRL",` `config/settings.py:26`
`    ...` `config/settings.py:54`
`    "TREET",` `config/settings.py:55`
`]`

Real KMI 30 snapshot with price / eps / pe / roe is kept in `KMI30_REAL_SNAPSHOT`:

`KMI30_REAL_SNAPSHOT = {` `config/settings.py:60`
`    "AIRLINK": {"price": 108.98, "eps": 9.01, "pe": 12.10, "roe": 23.10},` `config/settings.py:61`
`    ...` `config/settings.py:90`
`}`

The snapshot is used by `_fetch_real_snapshot`:

`def _fetch_real_snapshot() -> list:` `src/data_fetcher.py:153`
`for ticker in KMI30_TICKERS:` `src/data_fetcher.py:161`

## Data loading priority

`fetch_all` tries live API, then saved figures:

`def fetch_all(tickers=None) -> list:` `src/data_fetcher.py:343`
`# 1) Try the live API per ticker, when one is set up.` `src/data_fetcher.py:352`
`# 2) Fill the gaps from saved figures, then from the SCSTRade pages.` `src/data_fetcher.py:371`

Newer prices from saved PSX pages are applied at the end:

`return apply_saved_prices(records)` `src/data_fetcher.py:390`
