# CC-DES-108 · Should a withdrawal rewrite payment history?

**Synthetic CampusCore Design discussion** · Decision recorded
Direct Loans · Semester programs · 2026–27 · Release 26.3

## Trade-off

Replacing the original snapshot simplifies reporting but hides why the first payment was valid.

## Decision

Retain both snapshots. Order changes by effective time and payments by posting status. Never infer an automatic refund from a later drop.

## Related evidence

[CC-PRD-101](../prds/CC-PRD-101.md) · [CC-REG-109](../tests/CC-REG-109.md) · [FSA-2627-H4-CHANGE](../../public/FSA-2627-H4-CHANGE.md) · [FSA-2627-FAQ-17](../../public/FSA-2627-FAQ-17.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
