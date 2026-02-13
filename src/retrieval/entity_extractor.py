import json
import re
from pathlib import Path

from src.models.schemas import QueryFilters

# Load card names and issuers from manifest at import time
_MANIFEST_PATH = Path(__file__).parent.parent.parent / "data" / "manifest.json"
_manifest = json.loads(_MANIFEST_PATH.read_text())

# Generic words that appear in many card names — excluded from matching patterns
_GENERIC_WORDS = {"card", "visa", "mastercard", "signature", "world", "infinite", "elite", "credit"}

# Map distinctive card name tokens → card_id
_CARD_PATTERNS: list[tuple[re.Pattern, str]] = []
for card in _manifest:
    name = card["card_name"].lower()
    # Keep only distinctive words (longer than 2 chars, not generic)
    words = [w for w in re.split(r"[\s/]+", name) if len(w) > 2 and w not in _GENERIC_WORDS]
    if words:
        pattern = re.compile(
            r"\b" + r"\b.*?\b".join(re.escape(w) for w in words) + r"\b", re.IGNORECASE
        )
        _CARD_PATTERNS.append((pattern, card["card_id"]))

# Issuer → canonical issuer string
_ISSUER_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bamex\b|\bamerican express\b", re.IGNORECASE), "Amex"),
    (re.compile(r"\bchase\b", re.IGNORECASE), "Chase"),
    (re.compile(r"\bciti\b|\bcitibank\b", re.IGNORECASE), "Citi"),
    (re.compile(r"\bbank of america\b|\bboa\b", re.IGNORECASE), "Bank of America"),
    (re.compile(r"\bwells fargo\b", re.IGNORECASE), "Wells Fargo"),
    (re.compile(r"\bcapital one\b", re.IGNORECASE), "Capital One"),
    (re.compile(r"\bdiscover\b", re.IGNORECASE), "Discover"),
]

# Category keyword patterns
_CATEGORY_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\bannual fee\b|\byearly fee\b", re.IGNORECASE), "fees"),
    (
        re.compile(
            r"\breward[s]?\b|\bcashback\b|\bcash back\b|\bpoints\b|\bmiles\b", re.IGNORECASE
        ),
        "rewards",
    ),
    (
        re.compile(r"\bapr\b|\binterest rate\b|\bvariable rate\b|\bpurchase rate\b", re.IGNORECASE),
        "apr",
    ),
    (
        re.compile(r"\bforeign transaction\b|\bforeign fee\b|\binternational\b", re.IGNORECASE),
        "foreign_transaction",
    ),
    (
        re.compile(r"\bbenefit[s]?\b|\bperk[s]?\b|\bprotection\b|\binsurance\b", re.IGNORECASE),
        "benefits",
    ),
    (re.compile(r"\bcredit limit\b|\bcredit line\b", re.IGNORECASE), "credit_limit"),
    (re.compile(r"\bminimum payment\b|\bpayment due\b", re.IGNORECASE), "payments"),
    (re.compile(r"\bpenalt\w*\b|\blate fee\b|\bdefault\b", re.IGNORECASE), "penalties"),
]

# Comparison signal
_COMPARISON_PATTERN = re.compile(
    r"\bvs\.?\b|\bversus\b|\bcompare\b|\bcomparison\b|\bdifference\b|\bbetter\b|\bwhich is\b|\bshould i\b",
    re.IGNORECASE,
)


def extract_filters(query: str) -> QueryFilters:
    card_ids: list[str] = []
    issuers: list[str] = []
    categories: list[str] = []

    # Detect card names
    for pattern, card_id in _CARD_PATTERNS:
        if pattern.search(query) and card_id not in card_ids:
            card_ids.append(card_id)

    # Detect issuers (only add if not already covered by a specific card)
    for pattern, issuer in _ISSUER_PATTERNS:
        if pattern.search(query) and issuer not in issuers:
            issuers.append(issuer)

    # Detect categories
    for pattern, category in _CATEGORY_PATTERNS:
        if pattern.search(query) and category not in categories:
            categories.append(category)

    # Detect comparison intent
    is_comparison = bool(_COMPARISON_PATTERN.search(query))

    return QueryFilters(
        card_ids=card_ids,
        issuers=issuers,
        categories=categories,
        is_comparison=is_comparison,
    )
