# psx_analysis_kosha_code

Ranks PSX stocks by P/E, PEG, ROE and D/E.

    python3 -m src.main --top 25
    python3 -m src.main --top 25 --min-return 20   # needs a source with growth figures
    python3 -m unittest discover -s tests

Figures come from the live API (if one is set in `config/settings.py`), then the SCSTRade page, then a saved KMI 30
snapshot. Nothing is made up: a missing figure is shown as n/a and not scored, and a ticker without real data is left
out. The report warns when its figures are not live. It is a screening list, not investment advice.
