# edilint

Plain-English summaries (and soon checks) for EDIFACT/EANCOM files.

EDI viewers tell you what each field is *called*. edilint tells you what the
message *says*, and, in upcoming versions, what is *wrong* with it: invalid
pallet codes, line items that aren't on a pallet, quantities that don't add up.

It runs fully locally. Nothing is uploaded anywhere, so it is safe to use on
confidential trading-partner files.

> Status: early. Version 0.1 summarizes **DESADV** (despatch advice) messages.

## Install

```bash
git clone https://github.com/SaraAlbeyrouti/edilint.git
cd edilint
pip install -e ".[dev]"
```

## Usage

```bash
edilint summary samples/desadv_ok.edi
```

```text
Despatch advice DN-2026-0042 (original)
Message: DESADV D.01B, subset EAN008, ref 1

Interchange
  From:      4012345000016 (GS1 GLN)
  To:        4012345000009 (GS1 GLN)
  Prepared:  2026-11-30 21:00
  Reference: TEST0001

Header
  Document date:            2026-11-30
  Estimated delivery date:  2026-12-02
  Reference date:           2026-11-25
  Order number:             PO-77812

Parties
  Buyer:                    4012345000009 (GS1)
  Supplier:                 4012345000016 (GS1)
  Delivery party:           4012345000023 (GS1)

Packaging
  Shipment: 2 x ISO 1 pallet (EUR pallet, 80x120 cm)
  Level 2 (inside 1): 1 x ISO 1 pallet (EUR pallet, 80x120 cm), SSCC 340123450000000017
  Level 3 (inside 1): 1 x ISO 1 pallet (EUR pallet, 80x120 cm), SSCC 340123450000000024

Line items (2)
  1. 4012345001013 Organic Oat Drink 1L: 480 pieces (level 2)
     supplier article ART-1001, best before 2027-03-15
  2. 4012345001020 Almond Drink 1L: 320 pieces (level 3)
     supplier article ART-1002, best before 2027-02-20
```

Add `--json` for machine-readable output.

If the interchange is flagged as test data (UNB element 0035 = 1), edilint
prints a warning, because the recipient will not treat it as a live delivery.

### Exit codes

| Code | Meaning |
|------|---------|
| 0 | OK |
| 1 | Summary printed, with warnings (e.g. test flag set) |
| 2 | File could not be read, or message type not supported |

This makes edilint usable in scripts and CI pipelines.

### As a library

```python
import edilint

summary = edilint.parse("samples/desadv_ok.edi")  # or raw EDIFACT text
print(summary.order_reference)  # PO-77812
for line in summary.lines:
    print(line.item_id, line.quantity, line.unit)
```

## What it does not do (yet)

- No checks yet. It summarizes, it doesn't validate. Coming next: SSCC, GLN
  and GTIN check digits, and the pallet hierarchy (every line on a pallet,
  quantities adding up).
- Only DESADV. ORDERS and INVOIC are planned.
- It does not validate against the EDIFACT directory or any retailer's
  guideline. Use a directory validator for syntax-level checks.
- Only the first message of an interchange is summarized.

## Sample data

All files in `samples/` are synthetic. Company numbers (GLNs), product numbers
(GTINs) and pallet codes (SSCCs) are made up, with valid GS1 check digits.
Please never open an issue or pull request containing real trading-partner data.

## Development

```bash
pytest
ruff check . && ruff format --check .
```

Built on [pydifact](https://github.com/nerdocs/pydifact) for tokenizing.

## License

MIT
