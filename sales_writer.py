"""
sales_writer.py — Prepare and write matched rows to Sales Sheet.
NEVER calculates GST — the sheet formulas handle it.
NEVER overwrites existing rows.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional

SALES_COLUMNS = ["Date", "Invoice Number", "Claim Number", "Vehicle Number", "Amount"]


def _fmt_date(dt: Optional[datetime]) -> str:
    if not dt:
        return ""
    return dt.strftime("%d/%m/%Y") if isinstance(dt, datetime) else str(dt)


def prepare_rows(reconciled: List[Dict]) -> List[List[Any]]:
    """
    Return only SUCCESS rows as list-of-lists for batch append.
    Column order: Date | Invoice Number | Claim Number | Vehicle Number | Amount
    """
    rows = []
    for r in reconciled:
        if r.get("status") != "SUCCESS":
            continue
        rows.append([
            _fmt_date(r.get("date")),
            r.get("invoice_number", ""),
            r.get("claim_number", ""),
            r.get("vehicle_number", ""),
            r.get("amount", ""),
        ])
    return rows
