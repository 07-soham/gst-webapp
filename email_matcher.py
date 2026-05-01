"""
email_matcher.py — Search Gmail (IMAP) for payment advice emails.
Extracts vehicle number and claim number from matching emails.
"""

import imaplib
import email as email_lib
from datetime import datetime, timedelta
from typing import Optional, Tuple, List

from config import EMAIL_DATE_WINDOW_DAYS, AMOUNT_TOLERANCE_PCT
from utils.regex_patterns import (
    extract_vehicle_number, extract_claim_number,
    extract_amount, amounts_match,
    normalize_vehicle, normalize_claim,
)

STATUS_ACCEPT          = "ACCEPT"
STATUS_AMBIGUOUS       = "AMBIGUOUS_MATCH"
STATUS_EMAIL_NOT_FOUND = "EMAIL_NOT_FOUND"


def _get_email_body(msg) -> str:
    """Extract plain-text body from an email.Message object."""
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                try:
                    body += part.get_payload(decode=True).decode("utf-8", errors="replace")
                except Exception:
                    pass
    else:
        try:
            body = msg.get_payload(decode=True).decode("utf-8", errors="replace")
        except Exception:
            body = str(msg.get_payload())
    return body


def _extract_from_body(body: str, insurer_key: str) -> Tuple[Optional[str], Optional[str]]:
    v = extract_vehicle_number(body)
    c = extract_claim_number(body, insurer_key)
    return (normalize_vehicle(v) if v else None,
            normalize_claim(c) if c else None)


def search_emails_imap(
    gmail_user: str,
    app_password: str,
    sender_emails: List[str],
    txn_date: datetime,
    txn_amount: float,
    insurer_key: str,
    date_window: int = EMAIL_DATE_WINDOW_DAYS,
    amount_tol: float = AMOUNT_TOLERANCE_PCT,
) -> dict:
    """
    Search Gmail via IMAP for a matching payment advice.

    Returns dict with keys:
        status, vehicle_number, claim_number, match_count, note
    """
    if not gmail_user or not app_password:
        return _no_match("Gmail credentials not configured.")
    if not sender_emails:
        return _no_match("No sender emails configured for this insurer.")

    date_from = txn_date - timedelta(days=date_window)
    date_to   = txn_date + timedelta(days=date_window)

    candidates: List[Tuple[Optional[str], Optional[str]]] = []

    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(gmail_user, app_password)
        mail.select("inbox")

        for sender in sender_emails:
            date_str_from = date_from.strftime("%d-%b-%Y")
            date_str_to   = date_to.strftime("%d-%b-%Y")
            search_q = (
                f'(FROM "{sender}" '
                f'SINCE "{date_str_from}" '
                f'BEFORE "{date_str_to}")'
            )
            _, data = mail.search(None, search_q)
            if not data or not data[0]:
                continue

            for num in data[0].split():
                _, msg_data = mail.fetch(num, "(RFC822)")
                if not msg_data or not msg_data[0]:
                    continue
                raw = msg_data[0][1]
                msg = email_lib.message_from_bytes(raw)
                body = _get_email_body(msg)

                # Amount filter
                email_amount = extract_amount(body)
                if email_amount and not amounts_match(txn_amount, email_amount, amount_tol):
                    continue

                v, c = _extract_from_body(body, insurer_key)
                if v or c:
                    candidates.append((v, c))

        mail.logout()

    except imaplib.IMAP4.error as e:
        return _no_match(f"IMAP error: {e}")
    except Exception as e:
        return _no_match(f"Email search error: {e}")

    return _decide(candidates, txn_amount, txn_date, sender_emails, date_window)


def _decide(
    candidates: List[Tuple],
    txn_amount: float,
    txn_date: datetime,
    sender_emails: List[str],
    date_window: int,
) -> dict:
    if not candidates:
        return _no_match(
            f"No matching email found for ₹{txn_amount:,.2f} on "
            f"{txn_date.strftime('%d/%m/%Y')} "
            f"(±{date_window} days, senders: {sender_emails})"
        )
    if len(candidates) == 1:
        v, c = candidates[0]
        return {"status": STATUS_ACCEPT, "vehicle_number": v, "claim_number": c,
                "match_count": 1, "note": "Single email match."}

    unique = set(candidates)
    if len(unique) == 1:
        v, c = candidates[0]
        return {"status": STATUS_ACCEPT, "vehicle_number": v, "claim_number": c,
                "match_count": len(candidates),
                "note": f"{len(candidates)} emails found; all agree."}

    return {"status": STATUS_AMBIGUOUS, "vehicle_number": None, "claim_number": None,
            "match_count": len(candidates),
            "note": f"{len(candidates)} emails with conflicting data: {set(candidates)}. Manual review needed."}


def _no_match(note: str) -> dict:
    return {"status": STATUS_EMAIL_NOT_FOUND, "vehicle_number": None,
            "claim_number": None, "match_count": 0, "note": note}
