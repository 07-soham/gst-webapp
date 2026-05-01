"""
sheets_client.py — Google Sheets client (gspread).
"""

import json
import tempfile
import os
from typing import List, Any, Optional

import pandas as pd


def build_client(service_account_info: dict):
    """Build gspread client from service account dict (parsed JSON)."""
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        raise ImportError("Run: pip install gspread google-auth")

    creds = Credentials.from_service_account_info(
        service_account_info,
        scopes=[
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive.readonly",
        ],
    )
    return gspread.authorize(creds)


def build_client_from_file(path: str):
    with open(path) as f:
        info = json.load(f)
    return build_client(info)


def read_sheet(client, sheet_id: str, tab_name: str) -> List[List]:
    """Return all values from a worksheet as list-of-lists."""
    wb = client.open_by_key(sheet_id)
    ws = wb.worksheet(tab_name)
    return ws.get_all_values()


def batch_append(
    client,
    sheet_id: str,
    tab_name: str,
    rows: List[List[Any]],
) -> None:
    """Append rows in a single API call. Never overwrites existing data."""
    if not rows:
        return
    wb = client.open_by_key(sheet_id)
    ws = wb.worksheet(tab_name)
    ws.append_rows(rows, value_input_option="USER_ENTERED")


def get_advice_email(client, sheet_id: str, tab_name: str) -> Optional[str]:
    """Read the advice email address from cell A1 of the Sales Sheet."""
    import re
    wb = client.open_by_key(sheet_id)
    ws = wb.worksheet(tab_name)
    val = ws.cell(1, 1).value or ""
    m = re.search(r"[\w.\-+]+@[\w.\-]+\.\w+", val)
    return m.group(0) if m else None
