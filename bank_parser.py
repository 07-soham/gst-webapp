"""
bank_parser.py — Parse Bank of Baroda Excel statement.
Handles .xls (auto-converts) and .xlsx.
"""

import re
from datetime import datetime
from typing import Optional
import io

import pandas as pd

from config import (
    INSURER_CONFIGS,
    BANK_COL_DATE, BANK_COL_NARRATION, BANK_COL_CREDIT, BANK_COL_DEBIT,
    BANK_DATA_START,
)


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
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def load_bank_statement(file_obj, filename: str) -> pd.DataFrame:
    """
    Load bank statement from a file-like object (Streamlit UploadedFile).
    Returns DataFrame with columns: date, narration, credit, debit, _source_row.
    Only rows with credit > 0 are returned.
    """
    raw_bytes = file_obj.read() if hasattr(file_obj, "read") else file_obj
    engine = "xlrd" if filename.lower().endswith(".xls") else "openpyxl"
    df_raw = pd.read_excel(io.BytesIO(raw_bytes), sheet_name=0, header=None, dtype=str, engine=engine)

    if df_raw.shape[1] <= BANK_COL_CREDIT:
        raise ValueError(
            f"Bank statement has only {df_raw.shape[1]} columns; "
            f"expected at least {BANK_COL_CREDIT + 1}. "
            "Please check the file format."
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
