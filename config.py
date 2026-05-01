"""
config.py — Central configuration for GST Reconciliation Web App
Shree Surveyors & Loss Accessors
"""

# ---------------------------------------------------------------------------
# Insurer Configurations
# ---------------------------------------------------------------------------

INSURER_CONFIGS = {
    "Royal Sundaram": {
        "display_name": "Royal Sundaram General Insurance",
        "keywords": ["ROYAL SUNDARAM", "RSGIC"],
        "sender_emails": ["advices@royalsundaram.in", "payments@royalsundaram.in", "AdvicesIN@sc.com"],
        "tracker_sheet": "Royal",
        "invoice_prefix": "RSGIC/",
        "claim_patterns": [r"CV\d{8}", r"PM\d{8}"],
        "sales_sheet_tab": "3.ROYAL",
        "color": "#1E88E5",
    },
    "Future Generali": {
        "display_name": "Future Generali India Insurance",
        "keywords": ["FUTURE GENERALI", "GENERALI CENTRAL", "FGII"],
        "sender_emails": ["survey@futuregenerali.in", "payments@futuregenerali.in"],
        "tracker_sheet": "Future",
        "invoice_prefix": "FG/",
        "claim_patterns": [r"\d{10}"],
        "sales_sheet_tab": None,
        "color": "#E53935",
    },
    "Tata AIG": {
        "display_name": "Tata AIG General Insurance",
        "keywords": ["TATA AIG", "TATAAIG", "TAIG"],
        "sender_emails": ["survey@tataaig.com", "payments@tataaig.com"],
        "tracker_sheet": "Tata AIG",
        "invoice_prefix": "TAIG/",
        "claim_patterns": [r"30000\d{5}", r"72\d{8}", r"\d{10}"],
        "sales_sheet_tab": None,
        "color": "#43A047",
    },
    "New India Assurance": {
        "display_name": "New India Assurance",
        "keywords": ["NEW INDIA", "NIA"],
        "sender_emails": ["survey@newindia.co.in"],
        "tracker_sheet": "NIA",
        "invoice_prefix": "NIA/",
        "claim_patterns": [r"\d{12}"],
        "sales_sheet_tab": None,
        "color": "#FB8C00",
    },
    "Universal Sompo": {
        "display_name": "Universal Sompo General Insurance",
        "keywords": ["UNIVERSAL SOMPO"],
        "sender_emails": [],
        "tracker_sheet": "Universal Sompo",
        "invoice_prefix": "USGI/",
        "claim_patterns": [r"\d{10,12}"],
        "sales_sheet_tab": None,
        "color": "#8E24AA",
    },
    "Liberty": {
        "display_name": "Liberty General Insurance",
        "keywords": ["LIBERTY"],
        "sender_emails": [],
        "tracker_sheet": "Liberty",
        "invoice_prefix": "LIB/",
        "claim_patterns": [r"\d{10,12}"],
        "sales_sheet_tab": None,
        "color": "#00ACC1",
    },
    "United India": {
        "display_name": "United India Insurance",
        "keywords": ["UNITED INDIA", "UII"],
        "sender_emails": [],
        "tracker_sheet": "United",
        "invoice_prefix": "UII/",
        "claim_patterns": [r"\d{10,12}"],
        "sales_sheet_tab": None,
        "color": "#F4511E",
    },
    "HDFC ERGO": {
        "display_name": "HDFC ERGO General Insurance",
        "keywords": ["HDFC ERGO", "HDFC-ERGO"],
        "sender_emails": [],
        "tracker_sheet": "HDFC ERGO",
        "invoice_prefix": "HE/",
        "claim_patterns": [r"\d{10,12}"],
        "sales_sheet_tab": None,
        "color": "#039BE5",
    },
}

INSURER_NAMES = list(INSURER_CONFIGS.keys())

# ---------------------------------------------------------------------------
# Google Sheets
# ---------------------------------------------------------------------------

INVOICE_TRACKER_SHEET_ID = "1zfGqPXUT4nBnetvKsbNGRGL9Kyk0lbZCLW7HhckklME"

# ---------------------------------------------------------------------------
# Bank Statement Layout (Bank of Baroda export)
# Column indices are 0-based after .xls → .xlsx conversion
# ---------------------------------------------------------------------------
BANK_COL_DATE      = 1
BANK_COL_NARRATION = 6
BANK_COL_DEBIT     = 12
BANK_COL_CREDIT    = 18
BANK_HEADER_ROW    = 11   # 0-based row index of the column header row
BANK_DATA_START    = 12   # 0-based row index where transactions begin

# ---------------------------------------------------------------------------
# GST
# ---------------------------------------------------------------------------
GST_RATE = 0.18   # Reference only — the Sales Sheet formulas compute GST

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
EMAIL_DATE_WINDOW_DAYS = 3
AMOUNT_TOLERANCE_PCT   = 0.01   # ±1%
