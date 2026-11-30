"""Human-readable labels for common EANCOM code values.

Only the codes edilint uses today. Unknown codes are shown as-is.
"""

DATE_QUALIFIERS = {
    "2": "Requested delivery date",
    "11": "Despatch date",
    "17": "Estimated delivery date",
    "35": "Actual delivery date",
    "36": "Expiry date",
    "94": "Production date",
    "137": "Document date",
    "171": "Reference date",
    "361": "Best-before date",
}

PARTY_ROLES = {
    "BY": "Buyer",
    "SU": "Supplier",
    "DP": "Delivery party",
    "IV": "Invoicee",
    "ST": "Ship to",
    "SH": "Shipper",
    "SF": "Ship from",
    "CZ": "Consignor",
    "UC": "Ultimate consignee",
    "CA": "Carrier",
}

MESSAGE_FUNCTIONS = {
    "1": "cancellation",
    "5": "replacement",
    "7": "duplicate",
    "9": "original",
    "31": "copy",
}

PACKAGE_TYPES = {
    "200": "ISO 0 half pallet (80x60 cm)",
    "201": "ISO 1 pallet (EUR pallet, 80x120 cm)",
    "202": "ISO 2 pallet (100x120 cm)",
    "08": "non-returnable pallet",
    "09": "returnable pallet",
    "PX": "pallet",
    "CT": "carton",
    "BX": "box",
}

UNITS = {
    "PCE": "pieces",
    "EA": "each",
    "CT": "cartons",
    "KGM": "kg",
    "LTR": "litres",
    "MTR": "metres",
}

ID_AGENCIES = {
    "9": "GS1",
    "91": "assigned by supplier",
    "92": "assigned by buyer",
}

UNB_ID_QUALIFIERS = {
    "14": "GS1 GLN",
    "1": "DUNS",
    "ZZ": "mutually defined",
    "ZZZ": "mutually defined",
}


def label(table: dict[str, str], code: str) -> str:
    """Look up a code; fall back to the raw code."""
    return table.get(code, code)
