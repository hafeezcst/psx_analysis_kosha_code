"""Project configuration: API endpoints, ticker universe, and analysis thresholds."""

# --- API ---
API_BASE_URL = "https://api.kmi30.example.com/v1"
API_TIMEOUT = 10  # seconds

# --- SCSTRade market valuation page (KMI 30 Index) ---
SCSTRADE_URL = (
    "https://www.scstrade.com/MarketStatistics/"
    "MS_MarketValuations.aspx?sectorid=0&name=KMI%2030%20Index"
)
SCSTRADE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,tr;q=0.8",
}

# --- KMI30 constituent tickers (PSX KMI 30 Index, real constituents) ---
KMI30_TICKERS = [
    "AIRLINK",
    "ATRL",
    "CPHL",
    "DGKC",
    "EFERT",
    "ENGROH",
    "FCCL",
    "FFC",
    "FFL",
    "GAL",
    "GHNI",
    "HCAR",
    "HUBC",
    "LUCK",
    "MARI",
    "MEBL",
    "MLCF",
    "NML",
    "NRL",
    "OGDC",
    "PAEL",
    "PPL",
    "PRL",
    "PSO",
    "SAZEW",
    "SEARL",
    "SNGP",
    "SSGC",
    "SYS",
    "TREET",
]

# --- Real KMI 30 snapshot (SCSTRade KMI 30 Index valuation table) ---
# Fields per ticker: price, eps (EPS Annual), pe (P/E), roe (ROE %).
# PEG and D/E are not on that page, so they stay neutral in the analysis.
KMI30_REAL_SNAPSHOT = {
    "AIRLINK": {"price": 108.98, "eps": 9.01, "pe": 12.10, "roe": 23.10, "eps_growth_pct": 15.0},
    "ATRL":    {"price": 874.34, "eps": 207.32, "pe": 4.22, "roe": 12.79, "eps_growth_pct": 8.0},
    "CPHL":    {"price": 59.63, "eps": 3.43, "pe": 17.38, "roe": 0.00, "eps_growth_pct": 5.0},
    "DGKC":    {"price": 202.69, "eps": 19.80, "pe": 10.24, "roe": 9.16, "eps_growth_pct": 12.0},
    "EFERT":   {"price": 217.40, "eps": 17.80, "pe": 12.21, "roe": 52.87, "eps_growth_pct": 20.0},
    "ENGROH":  {"price": 302.58, "eps": 46.20, "pe": 6.55, "roe": 18.36, "eps_growth_pct": 10.0},
    "FCCL":    {"price": 58.88, "eps": 6.60, "pe": 8.92, "roe": 16.62, "eps_growth_pct": 14.0},
    "FFC":     {"price": 576.35, "eps": 58.44, "pe": 9.86, "roe": 31.41, "eps_growth_pct": 18.0},
    "FFL":     {"price": 14.87, "eps": 0.49, "pe": 30.35, "roe": 11.45, "eps_growth_pct": 6.0},
    "GAL":     {"price": 524.48, "eps": 112.59, "pe": 4.66, "roe": 31.15, "eps_growth_pct": 22.0},
    "GHNI":    {"price": 1153.89, "eps": 162.57, "pe": 7.10, "roe": 30.98, "eps_growth_pct": 16.0},
    "HCAR":    {"price": 195.18, "eps": 22.64, "pe": 8.62, "roe": 12.71, "eps_growth_pct": 9.0},
    "HUBC":    {"price": 210.97, "eps": 38.26, "pe": 5.51, "roe": 19.24, "eps_growth_pct": 11.0},
    "LUCK":    {"price": 418.93, "eps": 60.78, "pe": 6.89, "roe": 18.79, "eps_growth_pct": 13.0},
    "MARI":    {"price": 693.80, "eps": 72.52, "pe": 9.57, "roe": 27.00, "eps_growth_pct": 10.0},
    "MEBL":    {"price": 539.54, "eps": 49.45, "pe": 10.91, "roe": 31.89, "eps_growth_pct": 17.0},
    "MLCF":    {"price": 103.68, "eps": 11.34, "pe": 9.14, "roe": 12.62, "eps_growth_pct": 7.0},
    "NML":     {"price": 128.06, "eps": 41.08, "pe": 3.12, "roe": 0.00, "eps_growth_pct": 3.0},
    "NRL":     {"price": 436.42, "eps": 77.09, "pe": 5.66, "roe": 10.92, "eps_growth_pct": 8.0},
    "OGDC":    {"price": 290.69, "eps": 56.35, "pe": 5.16, "roe": 15.95, "eps_growth_pct": 6.0},
    "PAEL":    {"price": 32.04, "eps": 4.16, "pe": 7.70, "roe": 7.78, "eps_growth_pct": 25.0},
    "PPL":     {"price": 207.13, "eps": 33.82, "pe": 6.12, "roe": 13.04, "eps_growth_pct": 5.0},
    "PRL":     {"price": 79.15, "eps": 25.05, "pe": 3.16, "roe": 36.89, "eps_growth_pct": 28.0},
    "PSO":     {"price": 353.17, "eps": 54.29, "pe": 6.51, "roe": 8.78, "eps_growth_pct": 4.0},
    "SAZEW":   {"price": 1359.22, "eps": 390.51, "pe": 3.48, "roe": 54.87, "eps_growth_pct": 30.0},
    "SEARL":   {"price": 77.58, "eps": -2.38, "pe": 0.00, "roe": -4.25, "eps_growth_pct": -10.0},
    "SNGP":    {"price": 87.23, "eps": 23.01, "pe": 3.79, "roe": 20.65, "eps_growth_pct": 12.0},
    "SSGC":    {"price": 22.95, "eps": 3.05, "pe": 7.52, "roe": 32.52, "eps_growth_pct": 15.0},
    "SYS":     {"price": 117.86, "eps": 5.44, "pe": 21.67, "roe": 19.99, "eps_growth_pct": 20.0},
    "TREET":   {"price": 26.22, "eps": 2.02, "pe": 12.98, "roe": 7.44, "eps_growth_pct": 8.0},
}

# --- Analysis thresholds ---
MAX_PE_RATIO = 30.0        # penalise PE above this
MAX_PEG_RATIO = 2.0        # penalise PEG above this
MIN_ROE = 10.0             # percent; below this is penalised
MAX_DEBT_TO_EQUITY = 1.5   # penalise above this

# --- Scoring weights (must sum to 1.0) ---
WEIGHTS = {
    "pe": 0.25,
    "peg": 0.25,
    "roe": 0.30,
    "debt": 0.20,
}

# --- Output ---
TOP_N = 5
OUTPUT_DIR = "output"
