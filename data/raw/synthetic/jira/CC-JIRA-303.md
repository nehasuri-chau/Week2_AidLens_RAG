# CC-JIRA-303 · Request reduced a second time

**Synthetic CampusCore Jira defect** · Fixed in 26.3
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Enter a $4,000 request with a $5,500 eligible ceiling and 18 of 24 credits.

## Mock execution trace · reproduction only

```
base=4000 percent=75 limit=3000
```

## Expected behavior and finding

Expected a $4,125 reduced ceiling and $4,000 request cap. The request replaced the initial maximum.

## Related evidence

[CC-PRD-301](../prds/CC-PRD-301.md) · [CC-MAN-302](../manuals/CC-MAN-302.md) · [CC-REG-309](../tests/CC-REG-309.md) · [FSA-2627-H4-RATIO](../../public/FSA-2627-H4-RATIO.md) · [FSA-2627-H4-LIMIT](../../public/FSA-2627-H4-LIMIT.md) · [FSA-2627-FAQ-15](../../public/FSA-2627-FAQ-15.md)
