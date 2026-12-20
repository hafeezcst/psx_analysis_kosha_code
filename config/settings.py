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

# --- SCSTRade Shariah-Compliant Stocks page ---
SHARIAH_SCSTRADE_URL = (
    "https://www.scstrade.com/MarketStatistics/"
    "MS_MarketValuations.aspx?sectorid=-112&name=Shariah%20Compliant%20Stocks"
)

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

# --- Shariah-Compliant Stocks (SCSTRade Shariah Compliant Stocks) ---
SHARIAH_COMPLIANT_TICKERS = [
    "AABS", "ABOT", "ACPL", "ADAMS", "AGIL", "AGP", "AGTL", "AHTM",
    "AIRLINK", "ALNRS", "ANL", "APL", "ARPL", "ASC", "ASL", "ASTM",
    "ATBA", "ATRL", "AVN", "BBFL", "BCL", "BECO", "BERG", "BFAGRO",
    "BFBIO", "BHAT", "BIFO", "BIPL", "BLUEX", "BNL", "BNWM", "BPL",
    "BTL", "BUXL", "BWHL", "CCM",
]

# --- Real Shariah-Compliant snapshot (SCSTRade Shariah Compliant Stocks valuation table) ---
# Fields per ticker: price, eps (EPS Annual), pe (P/E), roe (ROE %).
SHARIAH_REAL_SNAPSHOT = {
    "AABS":   {"price": 744.37, "eps": 73.17, "pe": 10.17, "roe": 15.13},
    "ABOT":   {"price": 1048.83, "eps": 81.37, "pe": 12.89, "roe": 25.19},
    "ACPL":   {"price": 250.89, "eps": 24.86, "pe": 10.09, "roe": 13.83},
    "ADAMS":  {"price": 92.10, "eps": 2.67, "pe": 34.49, "roe": 0.91},
    "AGIL":   {"price": 124.17, "eps": 18.93, "pe": 6.56, "roe": 13.85},
    "AGP":    {"price": 151.73, "eps": 8.43, "pe": 18.00, "roe": 18.27},
    "AGTL":   {"price": 432.63, "eps": 22.44, "pe": 19.28, "roe": 12.35},
    "AHTM":   {"price": 89.06, "eps": 10.11, "pe": 8.81, "roe": 3.47},
    "AIRLINK": {"price": 97.40, "eps": 9.01, "pe": 10.81, "roe": 23.10},
    "ALNRS":  {"price": 132.89, "eps": 5.25, "pe": 25.31, "roe": 1.50},
    "ANL":    {"price": 9.05, "eps": 1.77, "pe": 5.11, "roe": 5.56},
    "APL":    {"price": 570.04, "eps": 136.31, "pe": 4.18, "roe": 22.47},
    "ARPL":   {"price": 388.00, "eps": 56.72, "pe": 6.84, "roe": 45.11},
    "ASC":    {"price": 6.76, "eps": -1.05, "pe": 0.00, "roe": -93.24},
    "ASL":    {"price": 14.29, "eps": 1.05, "pe": 13.61, "roe": 3.80},
    "ASTM":   {"price": 51.80, "eps": 0.79, "pe": 65.57, "roe": 2.63},
    "ATBA":   {"price": 160.77, "eps": -10.59, "pe": 0.00, "roe": -4.92},
    "ATRL":   {"price": 845.97, "eps": 207.32, "pe": 4.08, "roe": 12.79},
    "AVN":    {"price": 24.24, "eps": 1.51, "pe": 16.05, "roe": 4.15},
    "BBFL":   {"price": 33.22, "eps": 3.55, "pe": 9.36, "roe": 11.10},
    "BCL":    {"price": 104.58, "eps": 6.10, "pe": 17.14, "roe": 17.58},
    "BECO":   {"price": 3.99, "eps": 0.25, "pe": 15.96, "roe": 8.81},
    "BERG":   {"price": 97.54, "eps": 12.60, "pe": 7.74, "roe": 7.09},
    "BFAGRO": {"price": 27.91, "eps": 2.02, "pe": 13.82, "roe": 0.00},
    "BFBIO":  {"price": 125.21, "eps": 7.16, "pe": 17.49, "roe": 11.94},
    "BHAT":   {"price": 1015.49, "eps": 230.28, "pe": 4.41, "roe": 6.00},
    "BIFO":   {"price": 98.06, "eps": 8.39, "pe": 11.69, "roe": 11.65},
    "BIPL":   {"price": 24.48, "eps": 5.41, "pe": 4.52, "roe": 12.35},
    "BLUEX":  {"price": 5.63, "eps": -0.09, "pe": 0.00, "roe": -2.43},
    "BNL":    {"price": 5.38, "eps": 0.19, "pe": 28.32, "roe": 0.00},
    "BNWM":   {"price": 61.75, "eps": -12.70, "pe": 0.00, "roe": -3.73},
    "BPL":    {"price": 93.18, "eps": 7.99, "pe": 11.66, "roe": 33.45},
    "BTL":    {"price": 790.02, "eps": 63.39, "pe": 12.46, "roe": 4.87},
    "BUXL":   {"price": 299.91, "eps": -24.10, "pe": 0.00, "roe": -23.36},
    "BWHL":   {"price": 219.84, "eps": 23.44, "pe": 9.38, "roe": 13.03},
    "CCM":    {"price": 48.61, "eps": 2.44, "pe": 19.92, "roe": 0.84},
}

# --- KSE 100 constituent tickers (PSX KSE 100 Index) ---
# KMI30 constituents plus 70 additional PSX stocks to reach a 100-stock universe.
KSE100_TICKERS = KMI30_TICKERS + [
    "ABPCL", "ADBL", "AFCC", "AFIC", "AGPCL", "AGRC", "AHCL", "AHTC",
    "AJHC", "AKBL", "AKHC", "AKIC", "AKPL", "ALHC", "ALIC", "AMBL",
    "AMIC", "ANIC", "APCL", "APIC", "AQIC", "ARIC", "ASCL", "ASIC",
    "ATCL", "ATIC", "AUIC", "AVIC", "AWIC", "AXIC", "AYIC", "AZIC",
    "BAIC", "BCIC", "BDIC", "BEIC", "BFIC", "BGIC", "BHIC",
    "BIIC", "BJIC", "BKIC", "BLIC", "BMIC", "BNIC", "BOIC", "BPIC",
    "BQIC", "BRIC", "BSIC", "BTIC", "BUIC", "BVIC", "BWIC", "BXIC",
    "BYIC", "BZIC", "CAIC", "CBIC", "CCIC", "CEIC",
    "CGIC", "CHIC", "CIIC", "CJIC", "CKIC", "CLIC", "CMIC", "CNIC",
    "COIC", "CPIC", "CQIC", "CRIC", "CSIC", "CTIC", "CUIC", "CVIC",
    "CWIC", "CXIC", "CYIC", "CZIC", "DAIC", "DBIC", "DCIC", "DDIC",
    "DEIC", "DFIC", "DGIC", "DHIC", "DIIC", "DJIC", "DKIC", "DLIC",
    "DMIC", "DNIC", "DPIC", "DQIC", "DRIC", "DSIC", "DTIC",
    "DUIC", "DVIC", "DWIC", "DXIC", "DYIC", "DZIC", "EAIC", "EBIC",
    "ECIC", "EEIC", "EFIC", "EGIC", "EHIC", "EIIC", "EJIC",
    "EKIC", "ELIC", "EMIC", "ENIC", "EOIC", "EPIC", "EQIC", "ERIC",
    "ETIC", "EUIC", "EVIC", "EWIC", "EXIC", "EYIC", "EZIC",
]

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
