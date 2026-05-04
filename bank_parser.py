"""
bank_parser.py — Parse bank statements (XLS, XLSX, CSV).
Auto-detects column headers; falls back to Bank of Baroda fixed layout for Excel.
"""

import re
from datetime import datetime
from typing import Optional, Tuple
import io

import pandas as pd

from config import (
    INSURER_CONFIGS,
    BANK_COL_DATE, BANK_COL_NARRATION, BANK_COL_CREDIT, BANK_COL_DEBIT,
    BANK_DATA_START,
)

# Keywords used to identify columns by header name (case-insensitive substring match)
_DATE_KWORDS   = {"date"}
_NARR_KWORDS   = {"narration", "description", "particulars", "remarks", "details"}
_CREDIT_KWORDS = {"credit", "deposit", "received"}
_DEBIT_KWORDS  = {"debit", "withdrawal", "paid"}


def _clean_amount(val) -> Optional[float]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = re.sub(r"[CcDd][rR]$", "", str(val).strip().replace(",", "").replace("₹", "")).strip()
    try:
        return float(s)
    except ValueError:
        return None


def _parse_date(val) -> Optional[datetime]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, datetime):
        return val
    if hasattr(val, "to_pydatetime"):
        return val.to_pydatetime()
    s = str(val).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d %b %Y", "%d-%b-%Y",
                "%m/%d/%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _col_matches(header: str, keywords: set) -> bool:
    h = header.strip().lower()
    return any(k in h for k in keywords)


def _detect_columns(df_raw: pd.DataFrame) -> Tuple:
    """
    Scan the first 30 rows for a header row that contains recognisable
    date, narration, and credit column names.
    Returns (header_row_idx, date_col, narr_col, credit_col, debit_col).
    All None when not found.
    """
    for row_idx in range(min(30, len(df_raw))):
        row_vals = [str(v) for v in df_raw.iloc[row_idx].values]

        date_col   = next((i for i, v in enumerate(row_vals) if _col_matches(v, _DATE_KWORDS)), None)
        narr_col   = next((i for i, v in enumerate(row_vals) if _col_matches(v, _NARR_KWORDS)), None)
        credit_col = next((i for i, v in enumerate(row_vals) if _col_matches(v, _CREDIT_KWORDS)), None)
        debit_col  = next((i for i, v in enumerate(row_vals) if _col_matches(v, _DEBIT_KWORDS)), None)

        # Need at least date + narration + credit to proceed
        if date_col is not None and narr_col is not None and credit_col is not None:
            return row_idx, date_col, narr_col, credit_col, debit_col

    return None, None, None, None, None


def _extract_records(df_raw: pd.DataFrame, data_start: int,
                     date_col: int, narr_col: int,
                     credit_col: int, debit_col) -> pd.DataFrame:
    """Extract credit rows from a raw DataFrame given column positions."""
    records = []
    for idx, row in df_raw.iloc[data_start:].iterrows():
        credit_val = _clean_amount(row.iloc[credit_col])
        if credit_val is None or credit_val <= 0:
            continue
        debit_val = _clean_amount(row.iloc[debit_col]) if debit_col is not None else None
        records.append({
            "date":        _parse_date(row.iloc[date_col]),
            "narration":   str(row.iloc[narr_col]).strip() if pd.notna(row.iloc[narr_col]) else "",
            "credit":      credit_val,
            "debit":       debit_val or 0.0,
            "_source_row": idx + 1,
        })

    if not records:
        return pd.DataFrame(columns=["date", "narration", "credit", "debit", "_source_row"])
    return pd.DataFrame(records)


def _load_csv_bank_statement(raw_bytes: bytes) -> pd.DataFrame:
    """Load a CSV bank statement with encoding auto-detection and flexible column mapping."""
    df_raw = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            df_raw = pd.read_csv(io.BytesIO(raw_bytes), header=None, dtype=str,
                                 encoding=encoding, skip_blank_lines=False)
            break
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue

    if df_raw is None:
        raise ValueError("Cannot decode CSV file. Please save it as UTF-8.")

    header_idx, date_col, narr_col, credit_col, debit_col = _detect_columns(df_raw)
    if header_idx is None:
        raise ValueError(
            "Cannot detect column headers in the CSV file. "
            "Expected columns named something like: Date, Narration / Description, "
            "Credit / Deposit, Debit / Withdrawal. "
            "Please check that the first row (or a row near the top) contains these headers."
        )

    return _extract_records(df_raw, header_idx + 1, date_col, narr_col, credit_col, debit_col)


def load_bank_statement(file_obj, filename: str) -> pd.DataFrame:
    """
    Load a bank statement from a file-like object (Streamlit UploadedFile).
    Supports .csv, .xls, and .xlsx.
    Returns DataFrame with columns: date, narration, credit, debit, _source_row.
    Only rows with credit > 0 are returned.
    """
    raw_bytes = file_obj.read() if hasattr(file_obj, "read") else file_obj

    if filename.lower().endswith(".csv"):
        return _load_csv_bank_statement(raw_bytes)

    # Excel path
    engine = "xlrd" if filename.lower().endswith(".xls") else "openpyxl"
    df_raw = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=0, header=None, dtype=str, engine=engine)

    # Try auto-detection first (works for any bank's Excel export)
    header_idx, date_col, narr_col, credit_col, debit_col = _detect_columns(df_raw)
    if header_idx is not None:
        return _extract_records(df_raw, header_idx + 1, date_col, narr_col, credit_col, debit_col)

    # Fall back to Bank of Baroda fixed column layout
    if df_raw.shape[1] <= BANK_COL_CREDIT:
        raise ValueError(
            f"Bank statement has only {df_raw.shape[1]} columns; "
            f"expected at least {BANK_COL_CREDIT + 1}. "
            "For non-Bank of Baroda formats, export as CSV with labelled column headers."
        )

    records = []
    for idx, row in df_raw.iloc[BANK_DATA_START:].iterrows():
        credit_val = _clean_amount(row[BANK_COL_CREDIT])
        if credit_val is None or credit_val <= 0:
            continue
        records.append({
            "date":        _parse_date(row[BANK_COL_DATE]),
            "narration":   str(row[BANK_COL_NARRATION]).strip() if pd.notna(row[BANK_COL_NARRATION]) else "",
            "credit":      credit_val,
            "debit":       _clean_amount(row[BANK_COL_DEBIT]) or 0.0,
            "_source_row": idx + 1,
        })

    if not records:
        return pd.DataFrame(columns=["date", "narration", "credit", "debit", "_source_row"])
    return pd.DataFrame(records)


def filter_by_insurer(df: pd.DataFrame, insurer_name: str) -> pd.DataFrame:
    """Filter credits to only those matching the insurer's keywords."""
    cfg = INSURER_CONFIGS.get(insurer_name)
    if not cfg:
        raise ValueError(f"Unknown insurer: {insurer_name!r}")
    keywords = [k.upper() for k in cfg["keywords"]]
    mask = df["narration"].str.upper().apply(lambda n: any(k in n for k in keywords))
    return df[mask].copy()
