# Fund Holdings

## Data file

`data/fund_holdings.tsv` contains institutional holdings for LUCK, EFERT, HUBC.

Header:

`FUND_NAME FUND_MANAGER FUND_TYPE TICKER HOLDING_PCT AUM_M_PKR` `data/fund_holdings.tsv:1`

Sample rows:

`Al Meezan Mutual Fund Al Meezan Investments (Pvt) Ltd Equity Mutual Fund LUCK 2.45 15000.00` `data/fund_holdings.tsv:2`
`NBP Equity Fund NBP Fund Management Ltd Equity Mutual Fund LUCK 1.80 8500.00` `data/fund_holdings.tsv:3`
`Al Meezan Mutual Fund Al Meezan Investments (Pvt) Ltd Equity Mutual Fund EFERT 3.10 15000.00` `data/fund_holdings.tsv:7`
`Al Meezan Mutual Fund Al Meezan Investments (Pvt) Ltd Equity Mutual Fund HUBC 2.80 15000.00` `data/fund_holdings.tsv:12`

## Loading and annotation

`def load_fund_holdings(path: str = None) -> list:` `src/fund_holdings.py:30`
`def annotate_with_fund_holdings(records: list, holdings: list) -> list:` `src/fund_holdings.py:70`

Config points to the file:

`FUND_HOLDINGS_FILE = os.path.join(` `config/settings.py:118`
`    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),` `config/settings.py:119`
`    "data",` `config/settings.py:120`
`    "fund_holdings.tsv",` `config/settings.py:121`
`)`
