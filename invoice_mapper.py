"""
invoice_mapper.py — Match vehicle/claim numbers to invoice numbers
via the Claims Tracker (Google Sheets or local Excel).
"""

from typing import Optional, Tuple, Dict
import pandas as pd

from utils.regex_patterns import normalize_vehicle, normalize_claim

STATUS_FOUND     = "INVOICE_FOUND"
STATUS_NOT_FOUND = "INVOICE_NOT_FOUND"

_COL_BILL    = "Bill Number"
_COL_VEHICLE = "Vehicle Number"
_COL_CLAIM   = "Claim Number"


def _find_header_row(df_raw: pd.DataFrame) -> int:
    for i, row in df_raw.iterrows():
        if any(_COL_BILL in str(v) for v in row.values):
            return i
    raise ValueError(f"Cannot find header row with '{_COL_BILL}' in tracker sheet.")


def build_lookup_dicts(df_raw: pd.DataFrame) -> Tuple[Dict, Dict]:
    """
    Build claim→invoice and vehicle→invoice lookup dicts from a raw tracker DataFrame.
    Handles both pre-headered and offset-header layouts.
    """
    if _COL_BILL in df_raw.columns:
        df = df_raw.copy()
    else:
        try:
            h = _find_header_row(df_raw)
        except ValueError:
            return {}, {}
        df = df_raw.iloc[h + 1:].copy()
        df.columns = df_raw.iloc[h].values
        df = df.reset_index(drop=True)

    claim_map: Dict[str, str] = {}
    vehicle_map: Dict[str, str] = {}

    for _, row in df.iterrows():
        bill    = str(row.get(_COL_BILL, "")).strip()
        claim   = normalize_claim(str(row.get(_COL_CLAIM, "")))
        vehicle = normalize_vehicle(str(row.get(_COL_VEHICLE, "")))

        if not bill or bill.lower() in ("nan", ""):
            continue
        if claim:
            claim_map[claim] = bill
        if vehicle:
            vehicle_map[vehicle] = bill

    return claim_map, vehicle_map


def load_tracker_from_excel(path: str, sheet_name: str) -> Tuple[Dict, Dict]:
    df_raw = pd.read_excel(path, sheet_name=sheet_name, header=None, dtype=str)
    return build_lookup_dicts(df_raw)


def load_tracker_from_csv(path: str) -> Tuple[Dict, Dict]:
    df_raw = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            df_raw = pd.read_csv(path, header=None, dtype=str, encoding=encoding)
            break
        except (UnicodeDecodeError, pd.errors.ParserError):
            continue
    if df_raw is None:
        raise ValueError("Cannot decode CSV tracker file. Please save it as UTF-8.")
    return build_lookup_dicts(df_raw)


def load_tracker_from_gsheet(client, sheet_id: str, tab_name: str) -> Tuple[Dict, Dict]:
    wb = client.open_by_key(sheet_id)
    ws = wb.worksheet(tab_name)
    all_values = ws.get_all_values()
    if not all_values:
        return {}, {}
    df_raw = pd.DataFrame(all_values, dtype=str)
    return build_lookup_dicts(df_raw)


def find_invoice(
    vehicle_number: Optional[str],
    claim_number: Optional[str],
    claim_map: Dict,
    vehicle_map: Dict,
) -> dict:
    """
    Look up invoice number. Priority: claim first, vehicle second.
    """
    v = normalize_vehicle(vehicle_number) if vehicle_number else ""
    c = normalize_claim(claim_number)     if claim_number   else ""

    if c and c in claim_map:
        inv = claim_map[c]
        return {"status": STATUS_FOUND, "invoice_number": inv,
                "match_by": "claim", "note": f"Claim {c} → {inv}"}

    if v and v in vehicle_map:
        inv = vehicle_map[v]
        return {"status": STATUS_FOUND, "invoice_number": inv,
                "match_by": "vehicle", "note": f"Vehicle {v} → {inv}"}

    detail = ", ".join(filter(None, [f"claim='{c}'" if c else None,
                                      f"vehicle='{v}'" if v else None]))
    return {"status": STATUS_NOT_FOUND, "invoice_number": None,
            "match_by": None,
            "note": f"No tracker entry for {detail or 'no vehicle or claim provided'}."}
