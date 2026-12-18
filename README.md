# BOM Population Receipt

Compare a planned board-variant population list against an assembly export manifest. The receipt shows both per-SKU quantities and the individual reference checks, since aggregate counts cannot find swapped part assignments.

This is a standalone synthetic prototype inspired by [ProtoFlow AI](https://www.ycombinator.com/companies/protoflow-ai), which [documents BOM export and manufacturing checks](https://www.protoflow.ai/docs). It complements that workflow conceptually. It does not integrate with ProtoFlow, parse its export formats, verify an electrical design, or represent a known issue in its product. The fixture is a fictional, nonfunctional hobby display: it specifies mock assembly labels only, not a circuit or order.

## Run

Use Python 3.9+ with no dependencies:

```sh
python main.py demo.json
python -m unittest -v
```

Exit values: 0 for MATCH, 1 for HOLD, 2 for malformed input or usage error. The demo intentionally exits 1. The basic variant matches; the color variant puts the correct count of warm and amber LEDs on the wrong references, and adds a spare LED to a do-not-populate position. The color variant has three findings even though both planned SKU counts match.

## Manifest contract

- `variants`: object keyed by distinct variant names.
- Each variant has `planned` and `exported`, objects mapping board reference to a SKU token. The plan is authoritative and must be nonempty.
- A planned `null` means do not populate (DNP); omit that reference from the export. Exported nulls and repeated JSON keys are invalid.
- One reference equals one part on one board. Counts are per variant per board; no assembly lot quantities, CAD internals, or allowed substitutions.
- Matching is exact and case-sensitive. Variant names, references and SKU tokens start alphanumeric, then use alphanumerics, periods, underscores, or hyphens (max 80 characters). Output is sorted and deterministic.
- HOLD findings: unknown reference, missing required population, populated DNP, or wrong SKU. SKU deltas are exported minus planned.
