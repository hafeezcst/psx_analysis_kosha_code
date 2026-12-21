# Scoring and Ranking

## Weights and thresholds

Analysis thresholds:

`MAX_PE_RATIO = 30.0        # penalise PE above this` `config/settings.py:94`
`MAX_PEG_RATIO = 2.0        # penalise PEG above this` `config/settings.py:95`
`MIN_ROE = 10.0             # percent; below this is penalised` `config/settings.py:96`
`MAX_DEBT_TO_EQUITY = 1.5   # penalise above this` `config/settings.py:97`
`MIN_RETURN_PCT = 10.0       # minimum expected annual return (%) for a pick` `config/settings.py:98`

Projection horizon:

`PROJECTION_YEARS = 2.5      # number of years for projected return calculation` `config/settings.py:102`

Scoring weights:

`WEIGHTS = {` `config/settings.py:106`
`    "pe": 0.25,` `config/settings.py:107`
`    "peg": 0.25,` `config/settings.py:108`
`    "roe": 0.30,` `config/settings.py:109`
`    "debt": 0.20,` `config/settings.py:110`
`}`

## Scoring functions

`def _score_pe(pe: float) -> float:` `src/analysis.py:21`
`def _score_peg(peg: float) -> float:` `src/analysis.py:32`
`def _score_roe(roe: float) -> float:` `src/analysis.py:41`
`def _score_debt(debt_to_equity: float) -> float:` `src/analysis.py:50`

Composite scoring:

`def score_stock(record: dict) -> dict:` `src/analysis.py:61`
`composite = (` `src/analysis.py:68`
`    WEIGHTS["pe"] * s_pe` `src/analysis.py:69`
`    + WEIGHTS["peg"] * s_peg` `src/analysis.py:70`
`    + WEIGHTS["roe"] * s_roe` `src/analysis.py:71`
`    + WEIGHTS["debt"] * s_debt` `src/analysis.py:72`
`)`

Projected return uses the horizon:

`# Projected return over PROJECTION_YEARS years based on earnings growth` `src/analysis.py:78`
`projected_return = (base ** PROJECTION_YEARS - 1) * 100.0` `src/analysis.py:85`

## Ranking

`def rank_stocks(records: list, top_n: int = 30, min_return: float = None) -> list:` `src/analysis.py:108`
`scored.sort(key=lambda r: r["composite_score"], reverse=True)` `src/analysis.py:125`
