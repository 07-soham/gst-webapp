"""utils/regex_patterns.py — Vehicle, claim, amount extraction."""

import re
from typing import Optional

VEHICLE_RE = re.compile(
    r"\b([A-Z]{2})\s*[-]?\s*(\d{2})\s*[-]?\s*([A-Z]{1,3})\s*[-]?\s*(\d{4})\b",
    re.IGNORECASE,
)

CLAIM_PATTERNS = {
    "royal_sundaram": re.compile(r"\b(CV\d{8}|PM\d{8})\b", re.IGNORECASE),
    "tata_aig":       re.compile(r"\b(30000\d{5}|72\d{8}|\d{10})\b"),
    "future_generali":re.compile(r"\b(\d{10})\b"),
    "generic":        re.compile(r"\b([A-Z]{0,4}\d{8,12})\b", re.IGNORECASE),
}

AMOUNT_RE = re.compile(r"(?:rs\.?|inr|₹)?\s*([\d,]+\.?\d*)", re.IGNORECASE)


def extract_vehicle_number(text: str) -> Optional[str]:
    if not text:
        return None
    m = VEHICLE_RE.search(text)
    return "".join(m.groups()).upper().replace(" ", "").replace("-", "") if m else None


def normalize_vehicle(v) -> str:
    if not v:
        return ""
    return re.sub(r"[\s\-\n\r]", "", str(v).upper().strip())


def extract_claim_number(text: str, insurer_key: str = "generic") -> Optional[str]:
    if not text:
        return None
    key = insurer_key.lower().replace(" ", "_")
    pattern = CLAIM_PATTERNS.get(key, CLAIM_PATTERNS["generic"])
    m = pattern.search(text)
    return m.group(1).strip() if m else None


def normalize_claim(c) -> str:
    if not c:
        return ""
    return re.sub(r"[\s\n\r]", "", str(c).upper().strip())


def extract_amount(text: str) -> Optional[float]:
    if not text:
        return None
    matches = AMOUNT_RE.findall(text)
    amounts = []
    for m in matches:
        try:
            amounts.append(float(m.replace(",", "")))
        except ValueError:
            continue
    return max(amounts) if amounts else None


def amounts_match(a: float, b: float, tol: float = 0.01) -> bool:
    if b == 0:
        return a == 0
    return abs(a - b) / b <= tol
