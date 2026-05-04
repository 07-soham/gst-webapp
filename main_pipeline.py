"""
main_pipeline.py — Core reconciliation pipeline.
Called by app.py; returns a list of reconciled transaction dicts.
"""

from typing import List, Dict, Callable, Optional

from bank_parser import load_bank_statement, filter_by_insurer
from email_matcher import search_emails_imap, STATUS_ACCEPT, STATUS_EMAIL_NOT_FOUND
from invoice_mapper import find_invoice, STATUS_FOUND, STATUS_NOT_FOUND
from sales_writer import prepare_rows
from sheets_client import batch_append
from config import INSURER_CONFIGS, INVOICE_TRACKER_SHEET_ID


def run_reconciliation(
    # Inputs
    bank_file_obj,
    bank_filename: str,
    insurer_name: str,
    # Google Sheets
    gsheets_client,
    sales_sheet_id: str,
    # Email (optional)
    gmail_user: str = "",
    gmail_password: str = "",
    skip_email: bool = False,
    # Tracker fallback (optional)
    tracker_excel_path: str = "",
    # Write to sheet?
    dry_run: bool = False,
    # Progress callback (for Streamlit)
    progress_cb: Optional[Callable[[float, str], None]] = None,
) -> List[Dict]:
    """
    Full reconciliation pipeline.

    Returns list of dicts, one per credit transaction, with keys:
        date, amount, narration, email_status, email_note,
        vehicle_number, claim_number, invoice_status, invoice_note,
        invoice_number, match_by, status ("SUCCESS" | "EXCEPTION")
    """

    def _progress(pct: float, msg: str):
        if progress_cb:
            progress_cb(pct, msg)

    insurer_cfg = INSURER_CONFIGS.get(insurer_name)
    if not insurer_cfg:
        raise ValueError(f"Unknown insurer: {insurer_name!r}")

    tracker_sheet = insurer_cfg["tracker_sheet"]
    insurer_key   = tracker_sheet.lower().replace(" ", "_")

    # -----------------------------------------------------------------------
    # STEP 1: Parse & filter bank statement
    # -----------------------------------------------------------------------
    _progress(0.05, "📄 Parsing bank statement…")
    bank_df = load_bank_statement(bank_file_obj, bank_filename)
    _progress(0.15, f"🏦 Filtering {len(bank_df)} credits for {insurer_name}…")
    insurer_df = filter_by_insurer(bank_df, insurer_name)

    if insurer_df.empty:
        _progress(1.0, "⚠️ No matching transactions found.")
        return []

    # -----------------------------------------------------------------------
    # STEP 2: Load Invoice Tracker
    # -----------------------------------------------------------------------
    _progress(0.25, "📋 Loading Invoice Tracker…")
    claim_map: Dict = {}
    vehicle_map: Dict = {}
    tracker_error: str = ""

    if gsheets_client:
        try:
            from invoice_mapper import load_tracker_from_gsheet
            claim_map, vehicle_map = load_tracker_from_gsheet(
                gsheets_client, INVOICE_TRACKER_SHEET_ID, tracker_sheet
            )
        except Exception as e:
            tracker_error = str(e)

    if not claim_map and not vehicle_map and tracker_excel_path:
        from invoice_mapper import load_tracker_from_excel, load_tracker_from_csv
        try:
            if tracker_excel_path.lower().endswith(".csv"):
                claim_map, vehicle_map = load_tracker_from_csv(tracker_excel_path)
            else:
                claim_map, vehicle_map = load_tracker_from_excel(tracker_excel_path, tracker_sheet)
        except Exception as e:
            tracker_error = f"Local tracker also failed: {e}"

    if not claim_map and not vehicle_map:
        tracker_error = tracker_error or "Tracker could not be loaded."

    # -----------------------------------------------------------------------
    # STEP 3 + 4: Process each transaction
    # -----------------------------------------------------------------------
    reconciled: List[Dict] = []
    total = len(insurer_df)

    for i, (_, txn_row) in enumerate(insurer_df.iterrows()):
        pct = 0.30 + (i / total) * 0.55
        date_str = txn_row["date"].strftime("%d/%m/%Y") if txn_row.get("date") else "?"
        _progress(pct, f"🔄 Processing transaction {i+1}/{total}: ₹{txn_row['credit']:,.2f} on {date_str}…")

        txn = {
            "date":        txn_row["date"],
            "amount":      txn_row["credit"],
            "narration":   txn_row["narration"],
            "_source_row": txn_row.get("_source_row", ""),
        }

        # Email matching
        if skip_email or not gmail_user or not gmail_password:
            email_result = {
                "status":         STATUS_EMAIL_NOT_FOUND,
                "vehicle_number": None,
                "claim_number":   None,
                "match_count":    0,
                "note":           "Email search skipped — credentials not provided.",
            }
        else:
            email_result = search_emails_imap(
                gmail_user       = gmail_user,
                app_password     = gmail_password,
                sender_emails    = insurer_cfg.get("sender_emails", []),
                txn_date         = txn_row["date"],
                txn_amount       = txn_row["credit"],
                insurer_key      = insurer_key,
            )

        # Invoice matching
        if tracker_error and not claim_map and not vehicle_map:
            inv_result = {
                "status":         STATUS_NOT_FOUND,
                "invoice_number": None,
                "match_by":       None,
                "note":           f"Tracker unavailable: {tracker_error}",
            }
        else:
            inv_result = find_invoice(
                vehicle_number = email_result.get("vehicle_number"),
                claim_number   = email_result.get("claim_number"),
                claim_map      = claim_map,
                vehicle_map    = vehicle_map,
            )

        final_status = (
            "SUCCESS"
            if email_result["status"] == STATUS_ACCEPT
            and inv_result["status"] == STATUS_FOUND
            else "EXCEPTION"
        )

        reconciled.append({
            "date":            txn["date"],
            "amount":          txn["amount"],
            "narration":       txn["narration"],
            "_source_row":     txn["_source_row"],
            "email_status":    email_result["status"],
            "email_note":      email_result["note"],
            "vehicle_number":  email_result.get("vehicle_number"),
            "claim_number":    email_result.get("claim_number"),
            "invoice_status":  inv_result["status"],
            "invoice_note":    inv_result["note"],
            "invoice_number":  inv_result.get("invoice_number"),
            "match_by":        inv_result.get("match_by"),
            "status":          final_status,
        })

    # -----------------------------------------------------------------------
    # STEP 5: Write to Sales Sheet
    # -----------------------------------------------------------------------
    success_rows = prepare_rows(reconciled)
    if success_rows and not dry_run and gsheets_client and sales_sheet_id:
        _progress(0.88, f"📤 Writing {len(success_rows)} rows to Sales Sheet…")
        sales_tab = insurer_cfg.get("sales_sheet_tab") or "Sheet1"
        try:
            batch_append(gsheets_client, sales_sheet_id, sales_tab, success_rows)
        except Exception as e:
            # Don't fail the whole run — flag it
            for r in reconciled:
                if r["status"] == "SUCCESS":
                    r["status"] = "EXCEPTION"
                    r["invoice_note"] = f"Sheet write failed: {e}"

    _progress(1.0, "✅ Reconciliation complete.")
    return reconciled
