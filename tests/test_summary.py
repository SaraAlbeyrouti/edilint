from pathlib import Path

import pytest

import edilint
from edilint.cli import EXIT_ERROR, EXIT_OK, EXIT_WARNINGS, main

SAMPLES = Path(__file__).parent.parent / "samples"
OK = SAMPLES / "desadv_ok.edi"
TEST_FLAG = SAMPLES / "desadv_test_flag.edi"
CARTONS = SAMPLES / "desadv_cartons_d96a.edi"


def test_basic_summary():
    s = edilint.parse(OK)
    assert s.message.type == "DESADV"
    assert s.message.directory == "D.01B"
    assert s.message.subset == "EAN008"
    assert s.message.document_number == "DN-2026-0042"
    assert s.message.function == "original"
    assert s.order_reference == "PO-77812"

    parties = {p.role: p.id for p in s.parties}
    assert parties == {
        "BY": "4012345000009",
        "SU": "4012345000016",
        "DP": "4012345000023",
    }

    dates = {d.qualifier: d.value for d in s.dates}
    assert dates["17"] == "2026-12-02"
    assert dates["137"] == "2026-11-30"

    assert [(ln.item_id, ln.quantity, ln.unit) for ln in s.lines] == [
        ("4012345001013", "480", "PCE"),
        ("4012345001020", "320", "PCE"),
    ]
    assert s.lines[0].best_before == "2027-03-15"
    assert s.warnings == []


def test_packaging_hierarchy():
    s = edilint.parse(OK)
    (top,) = s.top_level_packages
    assert top.count == 2 and top.type_code == "201"
    pallets = [p for p in s.packages if p.parent_id == "1"]
    assert [p.ssccs for p in pallets] == [
        ["340123450000000017"],
        ["340123450000000024"],
    ]
    assert [ln.cps_id for ln in s.lines] == ["2", "3"]


def test_interchange():
    i = edilint.parse(OK).interchange
    assert i is not None
    assert i.sender == "4012345000016" and i.sender_qualifier == "14"
    assert i.prepared == "2026-11-30 21:00"
    assert i.control_reference == "TEST0001"
    assert i.is_test is False


def test_test_flag_warning(capsys):
    s = edilint.parse(TEST_FLAG)
    assert s.interchange is not None and s.interchange.is_test
    assert any("Test indicator" in w for w in s.warnings)
    assert main(["summary", str(TEST_FLAG)]) == EXIT_WARNINGS
    assert "WARNING" in capsys.readouterr().out


def test_test_flag_reads_element_0035_not_0029():
    # A "1" in processing priority (0029, element 9) must NOT count as test.
    text = OK.read_text().replace("+TEST0001'", "+TEST0001++++1'", 1)
    s = edilint.parse(text)
    assert s.interchange is not None and s.interchange.is_test is False


def test_one_line_and_no_una_give_same_summary():
    multi = OK.read_text()
    one_line = "".join(line.strip() for line in multi.splitlines())
    no_una = one_line.removeprefix("UNA:+.? '")
    assert edilint.parse(multi) == edilint.parse(one_line) == edilint.parse(no_una)


def test_nested_cartons_d96a_and_escape():
    s = edilint.parse(CARTONS)
    assert s.message.directory == "D.96A"
    assert s.message.subset == "EAN005"
    # PAC with a code list ("201::9") still gives the package type.
    (top,) = s.top_level_packages
    assert top.count == 2 and top.type_code == "201"
    cartons = [p for p in s.packages if p.type_code == "CT"]
    assert [(p.parent_id, p.count) for p in cartons] == [("2", 12), ("4", 8)]
    # Lines sit in the carton levels; batch and best-before are picked up.
    first = s.lines[0]
    assert first.cps_id == "3"
    assert first.batch == "L2611-07"
    assert first.best_before == "2027-06-01"
    assert first.supplier_article == "B-2207"
    # "?+" is an escaped plus sign inside the description.
    assert first.description == "Spelt Crackers + Dip 200g"
    # DTM with format 203 (date + time) is formatted.
    dates = {d.qualifier: d.value for d in s.dates}
    assert dates["137"] == "2026-11-28 08:15"


def test_non_desadv_is_rejected(capsys, tmp_path):
    orders = (
        "UNB+UNOC:3+4012345000009:14+4012345000016:14+261130:2100+ORD1'"
        "UNH+1+ORDERS:D:96A:UN:EAN008'BGM+220+PO-1+9'UNT+3+1'UNZ+1+ORD1'"
    )
    with pytest.raises(edilint.UnsupportedMessageError):
        edilint.parse(orders)
    f = tmp_path / "orders.edi"
    f.write_text(orders)
    assert main(["summary", str(f)]) == EXIT_ERROR
    assert "Only DESADV is supported" in capsys.readouterr().err


def test_unparseable_and_missing_files(tmp_path, capsys):
    empty = tmp_path / "empty.edi"
    empty.write_text("   ")
    assert main(["summary", str(empty)]) == EXIT_ERROR
    assert main(["summary", str(tmp_path / "nope.edi")]) == EXIT_ERROR
    assert "Error" in capsys.readouterr().err


def test_cli_ok_and_json(capsys):
    assert main(["summary", str(OK)]) == EXIT_OK
    assert "Despatch advice DN-2026-0042" in capsys.readouterr().out
    assert main(["summary", str(OK), "--json"]) == EXIT_OK
    assert '"order_reference": "PO-77812"' in capsys.readouterr().out
