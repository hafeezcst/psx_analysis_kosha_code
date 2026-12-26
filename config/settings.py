"""Project configuration: API endpoints, ticker universe, and analysis thresholds."""

import os

# --- API ---
# No live price service is set up. With PSX_API_URL set to one, live figures come first.
API_BASE_URL = os.environ.get("PSX_API_URL", "").rstrip("/")
API_TIMEOUT = 10  # seconds

# --- SCSTRade market valuation page (KSE 100 Index) ---
SCSTRADE_URL = (
    "https://www.scstrade.com/MarketStatistics/"
    "MS_MarketValuations.aspx?sectorid=-1&name=KSE%20100%20Index"
)
SCSTRADE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,tr;q=0.8",
}

# --- Per-ticker live quote URLs (ticker substituted at fetch time) ---
KSEALERT_URL = "https://ksealert.com/quote/{ticker}"
SCSTRADE_COMPANY_URL = "https://www.scstrade.com/stockscreening/SS_CompanySnapShot.aspx?symbol={ticker}"
PSX_COMPANY_URL = "https://dps.psx.com.pk/company/{ticker}"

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
    "AIRLINK": {"price": 108.98, "eps": 9.01, "pe": 12.10, "roe": 23.10},
    "ATRL":    {"price": 874.34, "eps": 207.32, "pe": 4.22, "roe": 12.79},
    "CPHL":    {"price": 59.63, "eps": 3.43, "pe": 17.38, "roe": 0.00},
    "DGKC":    {"price": 202.69, "eps": 19.80, "pe": 10.24, "roe": 9.16},
    "EFERT":   {"price": 217.40, "eps": 17.80, "pe": 12.21, "roe": 52.87},
    "ENGROH":  {"price": 302.58, "eps": 46.20, "pe": 6.55, "roe": 18.36},
    "FCCL":    {"price": 58.88, "eps": 6.60, "pe": 8.92, "roe": 16.62},
    "FFC":     {"price": 576.35, "eps": 58.44, "pe": 9.86, "roe": 31.41},
    "FFL":     {"price": 14.87, "eps": 0.49, "pe": 30.35, "roe": 11.45},
    "GAL":     {"price": 524.48, "eps": 112.59, "pe": 4.66, "roe": 31.15},
    "GHNI":    {"price": 1153.89, "eps": 162.57, "pe": 7.10, "roe": 30.98},
    "HCAR":    {"price": 195.18, "eps": 22.64, "pe": 8.62, "roe": 12.71},
    "HUBC":    {"price": 210.97, "eps": 38.26, "pe": 5.51, "roe": 19.24},
    "LUCK":    {"price": 418.93, "eps": 60.78, "pe": 6.89, "roe": 18.79},
    "MARI":    {"price": 693.80, "eps": 72.52, "pe": 9.57, "roe": 27.00},
    "MEBL":    {"price": 539.54, "eps": 49.45, "pe": 10.91, "roe": 31.89},
    "MLCF":    {"price": 103.68, "eps": 11.34, "pe": 9.14, "roe": 12.62},
    "NML":     {"price": 128.06, "eps": 41.08, "pe": 3.12, "roe": 0.00},
    "NRL":     {"price": 436.42, "eps": 77.09, "pe": 5.66, "roe": 10.92},
    "OGDC":    {"price": 290.69, "eps": 56.35, "pe": 5.16, "roe": 15.95},
    "PAEL":    {"price": 32.04, "eps": 4.16, "pe": 7.70, "roe": 7.78},
    "PPL":     {"price": 207.13, "eps": 33.82, "pe": 6.12, "roe": 13.04},
    "PRL":     {"price": 79.15, "eps": 25.05, "pe": 3.16, "roe": 36.89},
    "PSO":     {"price": 353.17, "eps": 54.29, "pe": 6.51, "roe": 8.78},
    "SAZEW":   {"price": 1359.22, "eps": 390.51, "pe": 3.48, "roe": 54.87},
    "SEARL":   {"price": 77.58, "eps": -2.38, "pe": 0.00, "roe": -4.25},
    "SNGP":    {"price": 87.23, "eps": 23.01, "pe": 3.79, "roe": 20.65},
    "SSGC":    {"price": 22.95, "eps": 3.05, "pe": 7.52, "roe": 32.52},
    "SYS":     {"price": 117.86, "eps": 5.44, "pe": 21.67, "roe": 19.99},
    "TREET":   {"price": 26.22, "eps": 2.02, "pe": 12.98, "roe": 7.44},
}

# --- Analysis thresholds ---
MAX_PE_RATIO = 30.0        # penalise PE above this
MAX_PEG_RATIO = 2.0        # penalise PEG above this
MIN_ROE = 10.0             # percent; below this is penalised
MAX_DEBT_TO_EQUITY = 1.5   # penalise above this
MIN_RETURN_PCT = 10.0       # minimum expected annual return (%) for a pick
MIN_EXPECTED_RETURN = MIN_RETURN_PCT

# --- Return projection settings ---
PROJECTION_YEARS = 2.0      # number of years for projected return calculation
MAX_RETURN_PE_THRESHOLD = 20.0  # PE threshold for maximum return calculation (PE expansion target)

# --- Scoring weights (must sum to 1.0) ---
WEIGHTS = {
    "pe": 0.25,
    "peg": 0.25,
    "roe": 0.30,
    "debt": 0.20,
}

# --- Fund holdings data ---
# Path to the optional fund holdings TSV file (data/fund_holdings.tsv).
# Columns: FUND_NAME, FUND_MANAGER, FUND_TYPE, TICKER, HOLDING_PCT, AUM_M_PKR.
# Without an external data source (MUFAP, SECP, PSX institutional filings),
# this file must be populated manually.
FUND_HOLDINGS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "fund_holdings.tsv",
)

# Placeholder for future MUFAP integration (not currently used).
MUFAP_BASE_URL = "https://www.mufap.org.pk"

# --- Qualitative tags ---
# Path to the optional tags TSV file (data/tags.tsv).
# Columns: TICKER, TAG.
TAGS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "tags.tsv",
)

# --- Output ---
TOP_N = 25
OUTPUT_DIR = "output"

# --- Recommended 18-stock portfolio for PKR 40 million, 2-year horizon ---
# Each entry: ticker -> target allocation percentage (must sum to 100).
# Based on KMI 30 inclusion, fund manager interest, ROE, P/E, and sector diversification.
RECOMMENDED_PORTFOLIO = {
    "MEBL":  6.5,   # Banking — best KMI30 bank, high ROE (31.89%)
    "LUCK":  6.5,   # Cement — KMI30, most fund holdings (5 funds), solid ROE
    "EFERT": 6.5,   # Fertilizer — KMI30, highest ROE (52.87%), 5 fund holdings
    "HUBC":  6.5,   # Power — KMI30, 9.61% dividend yield, 3 fund holdings
    "GAL":   6.0,   # Auto — very low P/E (4.45), high ROE (31.15%)
    "SAZEW": 6.0,   # Auto — lowest P/E (3.27), highest ROE (54.87%)
    "MARI":  6.0,   # Oil & Gas — KMI30, good ROE (27%), zero debt
    "PRL":   6.0,   # Oil & Gas — KMI30, very low P/E (3.15), high ROE (36.89%)
    "SNGP":  5.5,   # Gas — KMI30, very low P/E (3.52)
    "SSGC":  5.5,   # Gas — KMI30, high ROE (32.52%), zero debt
    "GLAXO": 5.5,   # Pharma — good ROE (29.77%), moderate P/E
    "HPL":   5.5,   # Pharma — high ROE (35.47%), large cap
    "HALEON":5.0,   # Pharma — high ROE (43.07%)
    "THCCL": 5.0,   # Cement — high ROE (38.17%)
    "MRNS":  5.0,   # Sugar — very low P/E (2.04), high ROE (45.6%)
    "IREIT": 5.0,   # REIT — very low P/E (2.19), provides REIT exposure
    "FABL":  4.5,   # Banking — low P/E (6.49), banking diversification
    "FFC":   3.5,   # Fertilizer — KMI30, high ROE (31.41%)
}

# Sector mapping for the recommended portfolio (used in report generation).
PORTFOLIO_SECTORS = {
    "MEBL":   "Banking",
    "FABL":   "Banking",
    "LUCK":   "Cement",
    "THCCL":  "Cement",
    "EFERT":  "Fertilizer",
    "FFC":    "Fertilizer",
    "HUBC":   "Power",
    "GAL":    "Auto",
    "SAZEW":  "Auto",
    "MARI":   "Oil & Gas",
    "PRL":    "Oil & Gas",
    "SNGP":   "Gas",
    "SSGC":   "Gas",
    "GLAXO":  "Pharma",
    "HPL":    "Pharma",
    "HALEON": "Pharma",
    "MRNS":   "Sugar",
    "IREIT":  "REIT",
}
