"""
exception_handler.py — Categorise, display, and export exception rows.
"""

import io
from datetime import datetime
from typing import List, Dict

import pandas as pd

ACTION_MAP = {
    "EMAIL_NOT_FOUND":   "Check email inbox manually for advice matching this amount & date.",
    "INVOICE_NOT_FOUND": "Verify vehicle/claim in Claims Tracker. May need a new entry.",
    "AMBIGUOUS_MATCH":   "Multiple conflicting emails — identify correct vehicle/claim manually.",
    "UNKNOWN":           "Manual review required.",
}

STATUS_LABELS = {
    "EMAIL_NOT_FOUND":   "📭 Email Not Found",
    "INVOICE_NOT_FOUND": "🔍 Invoice Not Found",
    "AMBIGUOUS_MATCH":   "⚠️ Ambiguous Match",
    "SUCCESS":           "✅ Success",
}


def classify(r: dict) -> str:
    es = r.get("email_status", "")
    invs = r.get("invoice_status", "")
    if es == "AMBIGUOUS_MATCH":
        return "AMBIGUOUS_MATCH"
    if es == "EMAIL_NOT_FOUND":
        return "EMAIL_NOT_FOUND"
    if invs == "INVOICE_NOT_FOUND":
        return "INVOICE_NOT_FOUND"
    return "UNKNOWN"


def get_exceptions(reconciled: List[Dict]) -> List[Dict]:
    return [r for r in reconciled if r.get("status") != "SUCCESS"]


def to_display_df(reconciled: List[Dict]) -> pd.DataFrame:
    """Build a display DataFrame from all reconciled rows (success + exceptions)."""
    rows = []
    for r in reconciled:
        exc_type = classify(r) if r.get("status") != "SUCCESS" else "SUCCESS"
        rows.append({
            "Date":           r.get("date").strftime("%d/%m/%Y") if r.get("date") else "",
            "Amount (₹)":     f"{r.get('amount', 0):,.2f}",
            "Invoice No.":    r.get("invoice_number") or "—",
            "Claim No.":      r.get("claim_number") or "—",
            "Vehicle No.":    r.get("vehicle_number") or "—",
            "Status":         STATUS_LABELS.get(exc_type, exc_type),
            "Note":           (r.get("email_note") or r.get("invoice_note") or "")[:120],
            "Action":         ACTION_MAP.get(exc_type, "") if exc_type != "SUCCESS" else "",
        })
    return pd.DataFrame(rows)


def exceptions_to_excel(reconciled: List[Dict], insurer_name: str) -> bytes:
    """Return exception report as Excel bytes (for Streamlit download button)."""
    exceptions = get_exceptions(reconciled)
    if not exceptions:
        return b""

    rows = []
    for r in exceptions:
        exc_type = classify(r)
        rows.append({
            "Date":           r.get("date").strftime("%d/%m/%Y") if r.get("date") else "",
            "Amount (₹)":     r.get("amount", ""),
            "Narration":      r.get("narration", ""),
            "Email Status":   r.get("email_status", ""),
            "Email Note":     r.get("email_note", ""),
            "Vehicle Number": r.get("vehicle_number") or "—",
            "Claim Number":   r.get("claim_number") or "—",
            "Invoice Status": r.get("invoice_status", ""),
            "Invoice Note":   r.get("invoice_note", ""),
            "Exception Type": exc_type,
            "Action Required": ACTION_MAP.get(exc_type, "Manual review required."),
        })

    df = pd.DataFrame(rows)

    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Font, Alignment
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Exceptions"

    # Title row
    title = (
        f"GST Reconciliation — Exception Report | {insurer_name} | "
        f"Generated: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    )
    ws.append([title])
    ws.merge_cells(f"A1:{get_column_letter(len(df.columns))}1")
    ws["A1"].font = Font(bold=True, size=13)
    ws["A1"].fill = PatternFill(start_color="1A237E", end_color="1A237E", fill_type="solid")
    ws["A1"].font = Font(bold=True, size=12, color="FFFFFF")

    # Headers
    ws.append(list(df.columns))
    for cell in ws[2]:
        cell.fill = PatternFill(start_color="283593", end_color="283593", fill_type="solid")
        cell.font = Font(bold=True, color="FFFFFF")
        cell.alignment = Alignment(horizontal="center")

    # Data rows with colour coding
    FILL_RED    = PatternFill(start_color="FFCDD2", end_color="FFCDD2", fill_type="solid")
    FILL_YELLOW = PatternFill(start_color="FFF9C4", end_color="FFF9C4", fill_type="solid")
    exc_col_idx = list(df.columns).index("Exception Type") + 1

    for row_vals in df.values.tolist():
        ws.append(row_vals)
        row_num = ws.max_row
        exc_val = str(ws.cell(row_num, exc_col_idx).value or "")
        fill = FILL_YELLOW if exc_val == "AMBIGUOUS_MATCH" else FILL_RED
        for c in range(1, len(df.columns) + 1):
            ws.cell(row_num, c).fill = fill

    # Column widths
    widths = [12, 12, 45, 22, 70, 20, 20, 22, 70, 22, 55]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
