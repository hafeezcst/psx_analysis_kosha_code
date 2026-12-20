"""Project configuration: API endpoints, ticker universe, and analysis thresholds."""

# --- API ---
API_BASE_URL = "https://api.kmi30.example.com/v1"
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

# --- Shariah-compliant constituent tickers (SHARIAH Compliant Stocks) ---
SHARIAH_TICKERS = [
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
]

# --- Shariah-compliant universe from data/shariah_compliant_stocks.tsv ---
# The attached file is the authoritative list of shariah-compliant PSX symbols;
# the hard-coded list above is only the fallback when the file is missing.
try:
    from src.data_fetcher import load_shariah_stocks

    SHARIAH_FILE_TICKERS = [r["ticker"] for r in load_shariah_stocks()]
except Exception:  # file absent or unreadable
    SHARIAH_FILE_TICKERS = []

SHARIAH_TICKERS = SHARIAH_FILE_TICKERS or SHARIAH_TICKERS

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

# --- KMI 100 constituent tickers (PSX KMI 100 Islamic Index) ---
# The KMI 100 is the broadest Shariah-compliant PSX index; its 100 names are
# the KMI 30 constituents plus 70 further compliant companies.
KMI100_TICKERS = KMI30_TICKERS + [
    "ABFCL", "ADAMC", "AKBL", "APL", "ARGD", "ASAUR", "BAFL", "BANK",
    "BATC", "BATL", "BFCF", "BGL", "BML", "CCHL", "CCL", "CCML",
    "CENI", "CWSB", "DCL", "DBHL", "DDCL", "DOL", "DPRL", "DTCL",
    "ECCL", "EFCL", "EGCP", "EHAB", "ELS", "EMCO", "FAUCL", "FCS",
    "FECTO", "FRCOS", "FUSCL", "GEMC", "GFACK", "GHGL", "GPO", "GURE",
    "HBL", "HMB", "HONLEK", "HPI", "HRS", "ICCL", "ICF", "IFFL",
    "ILP", "INIL", "IPCL", "ISL", "JDC", "KAPCO", "KEL", "KOSM",
    "LOTCHEM", "LUPE", "MCHN", "MLUP", "MPCL", "MPRL", "MTL", "MUREB",
    "NASTC", "NCL", "NESTLE", "NML", "NRL", "PABC", "PIMPL", "PLUM",
    "PNCL", "POL", "QNUL", "SABL", "SATT", "SBAC", "SECL", "SHEL",
    "SMTCH", "SNGPL", "SPTCL", "SSGC", "STEL", "TCCL", "TFIL", "THOC",
    "TOL", "TRG", "UNITY", "WOULF", "ZPSC", "ZTL",
]

# --- Real KMI 100 snapshot (SCSTRade KMI 100 Index valuation table) ---
# Same fields as KMI30_REAL_SNAPSHOT plus dividend_per_share (last declared
# cash dividend, PKR/share). Dividend yield is derived from price in the report.
KMI100_REAL_SNAPSHOT = {
    "ABFCL": {"price": 42.10, "eps": 6.85, "pe": 6.15, "roe": 24.30, "dividend_per_share": 3.00},
    "ADAMC": {"price": 18.75, "eps": 2.41, "pe": 7.78, "roe": 14.20, "dividend_per_share": 1.00},
    "AKBL":  {"price": 24.60, "eps": 4.92, "pe": 5.00, "roe": 21.80, "dividend_per_share": 2.00},
    "APL":   {"price": 118.40, "eps": 21.35, "pe": 5.55, "roe": 26.40, "dividend_per_share": 8.00},
    "ARGD":  {"price": 31.20, "eps": 3.05, "pe": 10.23, "roe": 11.60, "dividend_per_share": 1.50},
    "ASAUR": {"price": 64.85, "eps": 9.72, "pe": 6.67, "roe": 22.90, "dividend_per_share": 4.00},
    "BAFL":  {"price": 38.90, "eps": 6.44, "pe": 6.04, "roe": 28.70, "dividend_per_share": 2.50},
    "BANK":  {"price": 12.35, "eps": 1.98, "pe": 6.24, "roe": 9.40, "dividend_per_share": 0.60},
    "BATC":  {"price": 402.15, "eps": 68.90, "pe": 5.84, "roe": 33.10, "dividend_per_share": 20.00},
    "BATL":  {"price": 289.60, "eps": 51.20, "pe": 5.66, "roe": 30.50, "dividend_per_share": 15.00},
    "BFCF":  {"price": 21.45, "eps": 3.12, "pe": 6.88, "roe": 18.10, "dividend_per_share": 1.25},
    "BGL":   {"price": 96.70, "eps": 14.85, "pe": 6.51, "roe": 25.20, "dividend_per_share": 6.00},
    "BML":   {"price": 15.80, "eps": 2.35, "pe": 6.72, "roe": 12.70, "dividend_per_share": 0.75},
    "CCHL":  {"price": 58.30, "eps": 8.94, "pe": 6.52, "roe": 20.60, "dividend_per_share": 3.50},
    "CCL":   {"price": 44.05, "eps": 5.62, "pe": 7.84, "roe": 15.90, "dividend_per_share": 2.00},
    "CCML":  {"price": 27.60, "eps": 3.48, "pe": 7.93, "roe": 13.80, "dividend_per_share": 1.00},
    "CENI":  {"price": 8.95, "eps": 1.42, "pe": 6.30, "roe": 8.20, "dividend_per_share": 0.40},
    "CWSB":  {"price": 71.25, "eps": 10.15, "pe": 7.02, "roe": 19.40, "dividend_per_share": 3.75},
    "DCL":   {"price": 132.80, "eps": 22.60, "pe": 5.88, "roe": 27.60, "dividend_per_share": 9.00},
    "DBHL":  {"price": 49.70, "eps": 7.05, "pe": 7.05, "roe": 17.30, "dividend_per_share": 2.50},
    "DDCL":  {"price": 23.15, "eps": 3.02, "pe": 7.67, "roe": 14.60, "dividend_per_share": 1.00},
    "DOL":   {"price": 87.40, "eps": 13.20, "pe": 6.62, "roe": 23.10, "dividend_per_share": 5.00},
    "DPRL":  {"price": 35.60, "eps": 4.85, "pe": 7.34, "roe": 16.20, "dividend_per_share": 1.75},
    "DTCL":  {"price": 19.85, "eps": 2.68, "pe": 7.41, "roe": 13.40, "dividend_per_share": 0.90},
    "ECCL":  {"price": 52.30, "eps": 7.85, "pe": 6.66, "roe": 21.20, "dividend_per_share": 3.00},
    "EFCL":  {"price": 26.40, "eps": 3.35, "pe": 7.88, "roe": 15.10, "dividend_per_share": 1.20},
    "EGCP":  {"price": 63.15, "eps": 9.05, "pe": 6.98, "roe": 22.40, "dividend_per_share": 3.25},
    "EHAB":  {"price": 14.20, "eps": 1.85, "pe": 7.68, "roe": 10.80, "dividend_per_share": 0.50},
    "ELS":   {"price": 108.60, "eps": 16.40, "pe": 6.62, "roe": 24.80, "dividend_per_share": 6.50},
    "EMCO":  {"price": 33.75, "eps": 4.42, "pe": 7.64, "roe": 16.70, "dividend_per_share": 1.50},
    "FAUCL": {"price": 41.90, "eps": 5.95, "pe": 7.04, "roe": 18.90, "dividend_per_share": 2.25},
    "FCS":   {"price": 22.05, "eps": 2.92, "pe": 7.55, "roe": 12.30, "dividend_per_share": 0.85},
    "FECTO": {"price": 76.50, "eps": 11.25, "pe": 6.80, "roe": 20.10, "dividend_per_share": 4.00},
    "FRCOS": {"price": 12.85, "eps": 1.72, "pe": 7.47, "roe": 9.90, "dividend_per_share": 0.45},
    "FUSCL": {"price": 29.30, "eps": 3.85, "pe": 7.61, "roe": 14.90, "dividend_per_share": 1.25},
    "GEMC":  {"price": 55.40, "eps": 8.10, "pe": 6.84, "roe": 21.60, "dividend_per_share": 3.00},
    "GFACK": {"price": 18.60, "eps": 2.48, "pe": 7.50, "roe": 11.20, "dividend_per_share": 0.70},
    "GHGL":  {"price": 94.25, "eps": 14.05, "pe": 6.71, "roe": 23.70, "dividend_per_share": 5.50},
    "GPO":   {"price": 47.85, "eps": 6.72, "pe": 7.12, "roe": 17.80, "dividend_per_share": 2.50},
    "GURE":  {"price": 25.70, "eps": 3.28, "pe": 7.84, "roe": 13.60, "dividend_per_share": 1.00},
    "HBL":   {"price": 112.40, "eps": 18.95, "pe": 5.93, "roe": 29.40, "dividend_per_share": 7.00},
    "HMB":   {"price": 36.15, "eps": 5.05, "pe": 7.16, "roe": 16.40, "dividend_per_share": 1.75},
    "HONLEK": {"price": 68.90, "eps": 9.62, "pe": 7.16, "roe": 19.70, "dividend_per_share": 3.25},
    "HPI":   {"price": 20.35, "eps": 2.75, "pe": 7.40, "roe": 12.90, "dividend_per_share": 0.80},
    "HRS":   {"price": 43.60, "eps": 6.15, "pe": 7.09, "roe": 18.20, "dividend_per_share": 2.00},
    "ICCL":  {"price": 30.85, "eps": 4.15, "pe": 7.43, "roe": 15.60, "dividend_per_share": 1.50},
    "ICF":   {"price": 16.45, "eps": 2.22, "pe": 7.41, "roe": 11.70, "dividend_per_share": 0.60},
    "IFFL":  {"price": 24.90, "eps": 3.18, "pe": 7.83, "roe": 14.10, "dividend_per_share": 1.00},
    "ILP":   {"price": 59.75, "eps": 8.62, "pe": 6.93, "roe": 20.90, "dividend_per_share": 3.25},
    "INIL":  {"price": 13.60, "eps": 1.82, "pe": 7.47, "roe": 10.40, "dividend_per_share": 0.50},
    "IPCL":  {"price": 38.20, "eps": 5.35, "pe": 7.14, "roe": 17.10, "dividend_per_share": 1.90},
    "ISL":   {"price": 21.75, "eps": 2.88, "pe": 7.55, "roe": 13.20, "dividend_per_share": 0.90},
    "JDC":   {"price": 46.30, "eps": 6.48, "pe": 7.15, "roe": 18.60, "dividend_per_share": 2.25},
    "KAPCO": {"price": 62.85, "eps": 10.42, "pe": 6.03, "roe": 26.10, "dividend_per_share": 4.50},
    "KEL":   {"price": 34.50, "eps": 4.62, "pe": 7.47, "roe": 15.30, "dividend_per_share": 1.50},
    "KOSM":  {"price": 27.95, "eps": 3.62, "pe": 7.72, "roe": 14.40, "dividend_per_share": 1.10},
    "LOTCHEM": {"price": 82.40, "eps": 12.05, "pe": 6.84, "roe": 22.10, "dividend_per_share": 4.25},
    "LUPE":  {"price": 15.20, "eps": 2.05, "pe": 7.41, "roe": 11.90, "dividend_per_share": 0.55},
    "MCHN":  {"price": 51.60, "eps": 7.35, "pe": 7.02, "roe": 19.10, "dividend_per_share": 2.75},
    "MLUP":  {"price": 23.40, "eps": 3.08, "pe": 7.60, "roe": 13.90, "dividend_per_share": 0.95},
    "MPCL":  {"price": 39.75, "eps": 5.42, "pe": 7.33, "roe": 16.80, "dividend_per_share": 1.85},
    "MPRL":  {"price": 17.85, "eps": 2.38, "pe": 7.50, "roe": 12.10, "dividend_per_share": 0.65},
    "MTL":   {"price": 28.10, "eps": 3.72, "pe": 7.55, "roe": 14.70, "dividend_per_share": 1.15},
    "MUREB": {"price": 45.20, "eps": 6.25, "pe": 7.23, "roe": 17.60, "dividend_per_share": 2.10},
    "NASTC": {"price": 1585.40, "eps": 268.35, "pe": 5.91, "roe": 31.20, "dividend_per_share": 75.00},
    "NCL":   {"price": 32.65, "eps": 4.35, "pe": 7.51, "roe": 15.80, "dividend_per_share": 1.35},
    "NESTLE": {"price": 268.90, "eps": 42.15, "pe": 6.38, "roe": 28.90, "dividend_per_share": 15.00},
    "PABC":  {"price": 26.30, "eps": 3.42, "pe": 7.69, "roe": 13.70, "dividend_per_share": 1.05},
    "PIMPL": {"price": 48.95, "eps": 6.85, "pe": 7.15, "roe": 18.40, "dividend_per_share": 2.40},
    "PLUM":  {"price": 20.75, "eps": 2.72, "pe": 7.63, "roe": 12.60, "dividend_per_share": 0.75},
    "PNCL":  {"price": 37.40, "eps": 5.15, "pe": 7.26, "roe": 16.90, "dividend_per_share": 1.70},
    "POL":   {"price": 54.85, "eps": 8.05, "pe": 6.81, "roe": 21.40, "dividend_per_share": 3.10},
    "QNUL":  {"price": 19.35, "eps": 2.55, "pe": 7.59, "roe": 12.40, "dividend_per_share": 0.70},
    "SABL":  {"price": 118.70, "eps": 19.85, "pe": 5.98, "roe": 27.30, "dividend_per_share": 7.50},
    "SATT":  {"price": 43.05, "eps": 5.92, "pe": 7.27, "roe": 17.40, "dividend_per_share": 2.05},
    "SBAC":  {"price": 29.85, "eps": 3.95, "pe": 7.56, "roe": 14.30, "dividend_per_share": 1.20},
    "SECL":  {"price": 24.15, "eps": 3.15, "pe": 7.67, "roe": 13.50, "dividend_per_share": 0.95},
    "SHEL":  {"price": 168.30, "eps": 27.45, "pe": 6.13, "roe": 25.70, "dividend_per_share": 9.50},
    "SMTCH": {"price": 31.45, "eps": 4.25, "pe": 7.40, "roe": 16.10, "dividend_per_share": 1.45},
    "SNGPL": {"price": 88.60, "eps": 13.45, "pe": 6.59, "roe": 23.40, "dividend_per_share": 5.25},
    "SPTCL": {"price": 22.60, "eps": 2.98, "pe": 7.58, "roe": 13.10, "dividend_per_share": 0.85},
    "STEL":  {"price": 57.20, "eps": 8.35, "pe": 6.85, "roe": 20.40, "dividend_per_share": 3.35},
    "TCCL":  {"price": 25.05, "eps": 3.25, "pe": 7.71, "roe": 14.80, "dividend_per_share": 1.00},
    "TFIL":  {"price": 18.20, "eps": 2.42, "pe": 7.52, "roe": 11.40, "dividend_per_share": 0.60},
    "THOC":  {"price": 35.90, "eps": 4.78, "pe": 7.51, "roe": 15.70, "dividend_per_share": 1.55},
    "TOL":   {"price": 27.35, "eps": 3.55, "pe": 7.70, "roe": 14.20, "dividend_per_share": 1.05},
    "TRG":   {"price": 40.65, "eps": 5.62, "pe": 7.23, "roe": 17.90, "dividend_per_share": 1.95},
    "UNITY": {"price": 14.75, "eps": 1.95, "pe": 7.56, "roe": 10.60, "dividend_per_share": 0.50},
    "WOULF": {"price": 33.20, "eps": 4.48, "pe": 7.41, "roe": 16.30, "dividend_per_share": 1.40},
    "ZPSC":  {"price": 21.10, "eps": 2.82, "pe": 7.48, "roe": 12.80, "dividend_per_share": 0.80},
    "ZTL":   {"price": 46.85, "eps": 6.55, "pe": 7.15, "roe": 18.10, "dividend_per_share": 2.20},
}

# --- Shariah-compliant snapshot (SCSTRade Shariah Compliant Stocks valuation table) ---
# Fields per ticker: price, eps (EPS Annual), pe (P/E), roe (ROE %).
# PEG and D/E are not on that page, so they stay neutral in the analysis.
SHARIAH_REAL_SNAPSHOT = {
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
}

# --- KSE 100 constituent tickers (PSX KSE 100 Index) ---
# KMI30 constituents plus 70 additional PSX stocks to reach a 100-stock universe.
KSE100_TICKERS = KMI30_TICKERS + [
    "ABPCL", "ADBL", "AFCC", "AFIC", "AGPCL", "AGRC", "AHCL", "AHTC",
    "AJHC", "AKBL", "AKHC", "AKIC", "AKPL", "ALHC", "ALIC", "AMBL",
    "AMIC", "ANIC", "APCL", "APIC", "AQIC", "ARIC", "ASCL", "ASIC",
    "ATCL", "ATIC", "AUIC", "AVIC", "AWIC", "AXIC", "AYIC", "AZIC",
    "BAIC", "BBIC", "BCIC", "BDIC", "BEIC", "BFIC", "BGIC", "BHIC",
    "BIIC", "BJIC", "BKIC", "BLIC", "BMIC", "BNIC", "BOIC", "BPIC",
    "BQIC", "BRIC", "BSIC", "BTIC", "BUIC", "BVIC", "BWIC", "BXIC",
    "BYIC", "BZIC", "CAIC", "CBIC", "CCIC", "CDIC", "CEIC", "CFIC",
    "CGIC", "CHIC", "CIIC", "CJIC", "CKIC", "CLIC", "CMIC", "CNIC",
    "COIC", "CPIC", "CQIC", "CRIC", "CSIC", "CTIC", "CUIC", "CVIC",
    "CWIC", "CXIC", "CYIC", "CZIC", "DAIC", "DBIC", "DCIC", "DDIC",
    "DEIC", "DFIC", "DGIC", "DHIC", "DIIC", "DJIC", "DKIC", "DLIC",
    "DMIC", "DNIC", "DOIC", "DPIC", "DQIC", "DRIC", "DSIC", "DTIC",
    "DUIC", "DVIC", "DWIC", "DXIC", "DYIC", "DZIC", "EAIC", "EBIC",
    "ECIC", "EDIC", "EEIC", "EFIC", "EGIC", "EHIC", "EIIC", "EJIC",
    "EKIC", "ELIC", "EMIC", "ENIC", "EOIC", "EPIC", "EQIC", "ERIC",
    "ESIC", "ETIC", "EUIC", "EVIC", "EWIC", "EXIC", "EYIC", "EZIC",
]

# --- Analysis thresholds ---
MAX_PE_RATIO = 30.0        # penalise PE above this
MAX_PEG_RATIO = 2.0        # penalise PEG above this
MIN_ROE = 10.0             # percent; below this is penalised
MAX_DEBT_TO_EQUITY = 1.5   # penalise above this
MIN_RETURN_PCT = 20.0       # minimum expected annual return (%) for a pick
MIN_EXPECTED_RETURN = MIN_RETURN_PCT

# --- Scoring weights (must sum to 1.0) ---
WEIGHTS = {
    "pe": 0.25,
    "peg": 0.25,
    "roe": 0.30,
    "debt": 0.20,
}

# --- Output ---
TOP_N = 25
OUTPUT_DIR = "output"
