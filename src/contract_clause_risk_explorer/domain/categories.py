"""CUAD category vocabulary + a pure, deterministic category-presence check.

``CuadCategory`` is the full 41-label CUAD taxonomy (the checkable anchor the
absence-risk bound and the Track-1 recall metric rely on). We ship keyword
*screens* for a subset of ten high-risk categories: a hit is a cue for review,
not a legal conclusion, and the screen is deliberately shallow - it misses
paraphrased or counterintuitively-labelled clauses (measured recall ~0.80 over
the CUAD fixture), which is precisely what the model-driven path exists to catch.
"""

import re
from enum import StrEnum


class CuadCategory(StrEnum):
    DOCUMENT_NAME = "Document Name"
    PARTIES = "Parties"
    AGREEMENT_DATE = "Agreement Date"
    EFFECTIVE_DATE = "Effective Date"
    EXPIRATION_DATE = "Expiration Date"
    RENEWAL_TERM = "Renewal Term"
    NOTICE_TO_TERMINATE_RENEWAL = "Notice Period To Terminate Renewal"
    GOVERNING_LAW = "Governing Law"
    MOST_FAVORED_NATION = "Most Favored Nation"
    NON_COMPETE = "Non-Compete"
    EXCLUSIVITY = "Exclusivity"
    NO_SOLICIT_CUSTOMERS = "No-Solicit Of Customers"
    COMPETITIVE_RESTRICTION_EXCEPTION = "Competitive Restriction Exception"
    NO_SOLICIT_EMPLOYEES = "No-Solicit Of Employees"
    NON_DISPARAGEMENT = "Non-Disparagement"
    TERMINATION_FOR_CONVENIENCE = "Termination For Convenience"
    ROFR_ROFO_ROFN = "Rofr/Rofo/Rofn"
    CHANGE_OF_CONTROL = "Change Of Control"
    ANTI_ASSIGNMENT = "Anti-Assignment"
    REVENUE_PROFIT_SHARING = "Revenue/Profit Sharing"
    PRICE_RESTRICTIONS = "Price Restrictions"
    MINIMUM_COMMITMENT = "Minimum Commitment"
    VOLUME_RESTRICTION = "Volume Restriction"
    IP_OWNERSHIP_ASSIGNMENT = "Ip Ownership Assignment"
    JOINT_IP_OWNERSHIP = "Joint Ip Ownership"
    LICENSE_GRANT = "License Grant"
    NON_TRANSFERABLE_LICENSE = "Non-Transferable License"
    AFFILIATE_LICENSE_LICENSOR = "Affiliate License-Licensor"
    AFFILIATE_LICENSE_LICENSEE = "Affiliate License-Licensee"
    UNLIMITED_LICENSE = "Unlimited/All-You-Can-Eat-License"
    IRREVOCABLE_OR_PERPETUAL_LICENSE = "Irrevocable Or Perpetual License"
    SOURCE_CODE_ESCROW = "Source Code Escrow"
    POST_TERMINATION_SERVICES = "Post-Termination Services"
    AUDIT_RIGHTS = "Audit Rights"
    UNCAPPED_LIABILITY = "Uncapped Liability"
    CAP_ON_LIABILITY = "Cap On Liability"
    LIQUIDATED_DAMAGES = "Liquidated Damages"
    WARRANTY_DURATION = "Warranty Duration"
    INSURANCE = "Insurance"
    COVENANT_NOT_TO_SUE = "Covenant Not To Sue"
    THIRD_PARTY_BENEFICIARY = "Third Party Beneficiary"


# A short gap that tolerates newlines and decimal points inside a clause.
_G = r"[\s\S]{0,80}"

# Legal-meaning screens (not tuned per-excerpt). Subset of the 41; others
# have no screen and simply return absent (honest default for a shallow tool).
_SCREENS: dict[CuadCategory, str] = {
    CuadCategory.NON_COMPETE: (
        r"non-?compet|(?:not|no|neither)" + _G + r"compet|"
        r"(?:shall|will|agree)[\s\S]{0,40}not" + _G
        + r"(engage|carry on|conduct|solicit|associated)"
    ),
    CuadCategory.EXCLUSIVITY: (
        r"exclusiv|shall\s+not" + _G + r"(from any source other|only from|solely from)"
    ),
    CuadCategory.ANTI_ASSIGNMENT: (
        r"(no|not|neither)" + _G + r"assign|assign\w*" + _G + r"(consent|prior written)"
    ),
    CuadCategory.TERMINATION_FOR_CONVENIENCE: (
        r"terminat" + _G + r"(convenience|for any reason|without cause|at any time|"
        r"upon[\s\S]{0,40}notice|before the end of the term)"
    ),
    CuadCategory.LIQUIDATED_DAMAGES: r"liquidated damages",
    CuadCategory.CAP_ON_LIABILITY: (
        r"(aggregate|total|maximum|cumulative|sole)" + _G + r"(liab|remedy)|"
        r"(liab|damages|exceed)" + _G
        + r"(shall not exceed|not exceed|limited to|direct damages)|"
        r"in no event[\s\S]{0,120}exceed"
    ),
    CuadCategory.UNCAPPED_LIABILITY: (
        r"(unlimited|uncapped)|shall not limit|neither party shall be liable|"
        r"not" + _G + r"limit" + _G + r"liab"
    ),
    CuadCategory.AUDIT_RIGHTS: r"\baudit\b|inspect" + _G + r"(record|book)",
    CuadCategory.INSURANCE: r"\binsur(e|ed|es|ance|ing)\b",
    CuadCategory.MINIMUM_COMMITMENT: (
        r"(minimum|at least)" + _G
        + r"(purchase|commit|quantity|order|amount|payment|units|\$|record of play)"
    ),
}

SCREENED: frozenset[CuadCategory] = frozenset(_SCREENS)


def instantiates(text: str, category: CuadCategory) -> bool:
    """Does the clause text instantiate ``category`` by the shallow screen?"""
    return match_bounds(text, category) is not None


def match_bounds(text: str, category: CuadCategory) -> tuple[int, int] | None:
    """Offsets of the first screen hit for ``category``, or ``None``."""
    pattern = _SCREENS.get(category)
    if not pattern:
        return None
    match = re.search(pattern, text, re.IGNORECASE)
    return (match.start(), match.end()) if match else None


def detect_categories(text: str) -> frozenset[CuadCategory]:
    return frozenset(c for c in SCREENED if instantiates(text, c))
