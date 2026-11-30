"""Command-line interface: `edilint summary <file> [--json]`."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from edilint import __version__, parse
from edilint.desadv import DesadvSummary, describe_party_id, unit_label
from edilint.parser import EdilintError

EXIT_OK = 0
EXIT_WARNINGS = 1
EXIT_ERROR = 2


def format_text(s: DesadvSummary) -> str:
    out: list[str] = []
    m = s.message
    out.append(f"Despatch advice {m.document_number} ({m.function})")
    out.append(f"Message: {m.type} {m.directory}, subset {m.subset}, ref {m.reference}")

    for w in s.warnings:
        out.append(f"WARNING: {w}")

    if s.interchange:
        i = s.interchange
        out.append("")
        out.append("Interchange")
        out.append(f"  From:      {i.sender} ({describe_party_id(i.sender_qualifier)})")
        out.append(
            f"  To:        {i.recipient} ({describe_party_id(i.recipient_qualifier)})"
        )
        out.append(f"  Prepared:  {i.prepared}")
        out.append(f"  Reference: {i.control_reference}")

    if s.dates or s.order_reference:
        out.append("")
        out.append("Header")
        for d in s.dates:
            out.append(f"  {d.label + ':':<26}{d.value}")
        if s.order_reference:
            out.append(f"  {'Order number:':<26}{s.order_reference}")

    if s.parties:
        out.append("")
        out.append("Parties")
        for p in s.parties:
            agency = f" ({p.id_agency})" if p.id_agency else ""
            out.append(f"  {p.role_label + ':':<26}{p.id}{agency}")

    if s.packages:
        out.append("")
        out.append("Packaging")
        for top in s.top_level_packages:
            out.append(f"  Shipment: {top.count or '?'} x {top.type_label or '?'}")
        for p in s.packages:
            if not p.parent_id:
                continue
            sscc = f", SSCC {', '.join(p.ssccs)}" if p.ssccs else ""
            out.append(
                f"  Level {p.cps_id} (inside {p.parent_id}): "
                f"{p.count or '?'} x {p.type_label or '?'}{sscc}"
            )

    out.append("")
    out.append(f"Line items ({len(s.lines)})")
    for ln in s.lines:
        qty = f"{ln.quantity} {unit_label(ln.unit)}".strip() or "no quantity"
        desc = f" {ln.description}" if ln.description else ""
        out.append(f"  {ln.number}. {ln.item_id}{desc}: {qty} (level {ln.cps_id})")
        extras = []
        if ln.supplier_article:
            extras.append(f"supplier article {ln.supplier_article}")
        if ln.batch:
            extras.append(f"batch {ln.batch}")
        if ln.best_before:
            extras.append(f"best before {ln.best_before}")
        if extras:
            out.append(f"     {', '.join(extras)}")

    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="edilint",
        description="Plain-English summaries and checks for EDIFACT/EANCOM files.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    summary = sub.add_parser("summary", help="Summarize a DESADV file.")
    summary.add_argument("file", type=Path, help="Path to an EDIFACT file")
    summary.add_argument("--json", action="store_true", help="Output JSON")

    args = parser.parse_args(argv)

    try:
        result = parse(args.file)
    except FileNotFoundError:
        print(f"Error: file not found: {args.file}", file=sys.stderr)
        return EXIT_ERROR
    except EdilintError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.json:
        print(json.dumps(asdict(result), indent=2, ensure_ascii=False))
    else:
        print(format_text(result))

    return EXIT_WARNINGS if result.warnings else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
