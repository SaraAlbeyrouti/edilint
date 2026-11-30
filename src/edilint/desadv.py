"""Build a summary of a DESADV (despatch advice) message."""

from __future__ import annotations

from dataclasses import dataclass, field

from edilint.codes import (
    DATE_QUALIFIERS,
    ID_AGENCIES,
    MESSAGE_FUNCTIONS,
    PACKAGE_TYPES,
    PARTY_ROLES,
    UNB_ID_QUALIFIERS,
    UNITS,
    label,
)
from edilint.parser import EdilintError, ParseError, Segment

# Position of the test indicator (data element 0035) in UNB, 0-based.
UNB_TEST_INDICATOR = 10


class UnsupportedMessageError(EdilintError):
    """The file is valid EDIFACT but not a message type we support yet."""


@dataclass
class Interchange:
    sender: str
    sender_qualifier: str
    recipient: str
    recipient_qualifier: str
    prepared: str
    control_reference: str
    is_test: bool


@dataclass
class MessageInfo:
    reference: str
    type: str
    directory: str  # e.g. "D.01B"
    subset: str  # e.g. "EAN008"
    document_number: str
    function: str  # e.g. "original"


@dataclass
class DateEntry:
    qualifier: str
    label: str
    value: str


@dataclass
class Party:
    role: str
    role_label: str
    id: str
    id_agency: str


@dataclass
class Package:
    cps_id: str
    parent_id: str  # "" for the top level (the whole shipment)
    count: int | None
    type_code: str
    type_label: str
    ssccs: list[str] = field(default_factory=list)


@dataclass
class Line:
    number: str
    item_id: str
    item_id_type: str
    supplier_article: str
    description: str
    quantity: str
    unit: str
    cps_id: str
    best_before: str = ""
    batch: str = ""


@dataclass
class DesadvSummary:
    interchange: Interchange | None
    message: MessageInfo
    dates: list[DateEntry]
    order_reference: str
    parties: list[Party]
    packages: list[Package]
    lines: list[Line]
    warnings: list[str]

    @property
    def top_level_packages(self) -> list[Package]:
        return [p for p in self.packages if not p.parent_id]


def format_date(value: str, fmt: str) -> str:
    """Format EDIFACT dates (102 = CCYYMMDD, 203/204 = with time)."""
    if fmt == "102" and len(value) == 8:
        return f"{value[:4]}-{value[4:6]}-{value[6:]}"
    if fmt in ("203", "204") and len(value) >= 12:
        return f"{value[:4]}-{value[4:6]}-{value[6:8]} {value[8:10]}:{value[10:12]}"
    return value


def _format_unb_datetime(date: str, time: str) -> str:
    if len(date) == 6:  # syntax 3: YYMMDD
        date = "20" + date
    if len(date) == 8:
        date = f"{date[:4]}-{date[4:6]}-{date[6:]}"
    if len(time) == 4:
        time = f"{time[:2]}:{time[2:]}"
    return f"{date} {time}".strip()


def _interchange(seg: Segment) -> Interchange:
    return Interchange(
        sender=seg.get(1, 0),
        sender_qualifier=seg.get(1, 1),
        recipient=seg.get(2, 0),
        recipient_qualifier=seg.get(2, 1),
        prepared=_format_unb_datetime(seg.get(3, 0), seg.get(3, 1)),
        control_reference=seg.get(4),
        is_test=seg.get(UNB_TEST_INDICATOR) == "1",
    )


def _split_messages(segments: list[Segment]) -> list[list[Segment]]:
    """Group segments into messages (UNH ... UNT)."""
    messages: list[list[Segment]] = []
    current: list[Segment] | None = None
    for seg in segments:
        if seg.tag == "UNH":
            current = [seg]
        elif current is not None:
            current.append(seg)
            if seg.tag == "UNT":
                messages.append(current)
                current = None
    if current:  # message without UNT; keep it, a later check can complain
        messages.append(current)
    return messages


def summarize(segments: list[Segment]) -> DesadvSummary:
    unb = next((s for s in segments if s.tag == "UNB"), None)
    interchange = _interchange(unb) if unb else None

    messages = _split_messages(segments)
    if not messages:
        raise ParseError("No message found (missing UNH segment).")

    msg = messages[0]
    unh = msg[0]
    msg_type = unh.get(1, 0)
    if msg_type != "DESADV":
        raise UnsupportedMessageError(
            f"This is a {msg_type or 'unknown'} message. "
            "Only DESADV is supported for now."
        )

    warnings: list[str] = []
    if interchange and interchange.is_test:
        warnings.append(
            "Test indicator is set (UNB 0035 = 1). "
            "The recipient will treat this as test data, not a live delivery."
        )
    if len(messages) > 1:
        warnings.append(
            f"The interchange contains {len(messages)} messages; "
            "only the first one is summarized."
        )

    info = MessageInfo(
        reference=unh.get(0),
        type=msg_type,
        directory=f"{unh.get(1, 1)}.{unh.get(1, 2)}",
        subset=unh.get(1, 4),
        document_number="",
        function="",
    )

    dates: list[DateEntry] = []
    parties: list[Party] = []
    packages: list[Package] = []
    lines: list[Line] = []
    order_reference = ""

    in_detail = False  # becomes True at the first CPS (detail section)
    package: Package | None = None
    line: Line | None = None

    for seg in msg:
        tag = seg.tag
        if tag == "BGM":
            info.document_number = seg.get(1)
            info.function = label(MESSAGE_FUNCTIONS, seg.get(2))
        elif tag == "CPS":
            in_detail = True
            line = None
            package = Package(
                cps_id=seg.get(0),
                parent_id=seg.get(1),
                count=None,
                type_code="",
                type_label="",
            )
            packages.append(package)
        elif tag == "PAC" and package is not None:
            count = seg.get(0)
            type_code = seg.get(2, 0)
            # The first PAC of a CPS describes that level.
            if package.count is None:
                package.count = int(count) if count.isdigit() else None
                package.type_code = type_code
                package.type_label = label(PACKAGE_TYPES, type_code)
        elif tag == "GIN":
            qualifier, value = seg.get(0), seg.get(1)
            if qualifier == "BJ" and package is not None and line is None:
                package.ssccs.append(value)
            elif qualifier == "BX" and line is not None:
                line.batch = value
        elif tag == "LIN":
            line = Line(
                number=seg.get(0),
                item_id=seg.get(2, 0),
                item_id_type=seg.get(2, 1),
                supplier_article="",
                description="",
                quantity="",
                unit="",
                cps_id=package.cps_id if package else "",
            )
            lines.append(line)
        elif tag == "PIA" and line is not None:
            for el in seg.elements[1:]:
                if len(el) > 1 and el[1] == "SA":
                    line.supplier_article = el[0]
        elif tag == "IMD" and line is not None:
            line.description = seg.get(2, 3)
        elif tag == "QTY" and line is not None and seg.get(0, 0) == "12":
            line.quantity = seg.get(0, 1)
            line.unit = seg.get(0, 2)
        elif tag == "DTM":
            qualifier = seg.get(0, 0)
            value = format_date(seg.get(0, 1), seg.get(0, 2))
            if line is not None and qualifier == "361":
                line.best_before = value
            elif not in_detail:
                dates.append(
                    DateEntry(qualifier, label(DATE_QUALIFIERS, qualifier), value)
                )
        elif tag == "RFF" and not in_detail and seg.get(0, 0) == "ON":
            order_reference = seg.get(0, 1)
        elif tag == "NAD":
            role = seg.get(0)
            parties.append(
                Party(
                    role=role,
                    role_label=label(PARTY_ROLES, role),
                    id=seg.get(1, 0),
                    id_agency=label(ID_AGENCIES, seg.get(1, 2)),
                )
            )

    return DesadvSummary(
        interchange=interchange,
        message=info,
        dates=dates,
        order_reference=order_reference,
        parties=parties,
        packages=packages,
        lines=lines,
        warnings=warnings,
    )


def describe_party_id(qualifier: str) -> str:
    return label(UNB_ID_QUALIFIERS, qualifier)


def unit_label(unit: str) -> str:
    return label(UNITS, unit)
