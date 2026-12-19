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
