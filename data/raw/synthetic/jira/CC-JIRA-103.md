# CC-JIRA-103 · Spring job reads stale fall credits

**Synthetic CampusCore Jira defect** · Fixed in 26.3
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Pay at 12 credits, withdraw six after payment, then register for six in spring. Rebuild from the overnight snapshot.

## Mock execution trace · reproduction only

```
fall_current=6 fall_used=12 spring=6 denominator=24 percent=75
```

## Expected behavior and finding

Expected 50%. The overnight job reused the payment snapshot; interactive refresh used six.

## Related evidence

[CC-PRD-101](../prds/CC-PRD-101.md) · [CC-MAN-102](../manuals/CC-MAN-102.md) · [CC-REG-109](../tests/CC-REG-109.md) · [FSA-2627-H4-CHANGE](../../public/FSA-2627-H4-CHANGE.md) · [FSA-2627-FAQ-17](../../public/FSA-2627-FAQ-17.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
