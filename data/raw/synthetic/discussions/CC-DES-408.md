# CC-DES-408 · Can payment date serve as a year fallback?

**Synthetic CampusCore Design discussion** · Decision recorded
Direct Loans · Semester programs · 2026–27 · Release 26.3

## Trade-off

The import team proposed using the first payment date when the year field is blank. A crossover loan can start before July.

## Decision

Reject the fallback. Ask for the assigned year and retain the dates as separate evidence.

## Related evidence

[CC-PRD-401](../prds/CC-PRD-401.md) · [CC-REG-409](../tests/CC-REG-409.md) · [FSA-2627-H4-SCOPE](../../public/FSA-2627-H4-SCOPE.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
