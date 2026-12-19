# CC-JIRA-305 · Subsidized maximum added to combined limit

**Synthetic CampusCore Jira defect** · Under investigation
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Select the standard dependent first-year Table 1A profile without additional unsubsidized eligibility.

## Mock execution trace · reproduction only

```
combined=5500 sublimit=3500 base=9000
```

## Expected behavior and finding

The starting ceiling should be $5,500, not $9,000. The breakdown row was counted twice.

## Related evidence

[CC-PRD-301](../prds/CC-PRD-301.md) · [CC-MAN-302](../manuals/CC-MAN-302.md) · [FSA-2627-H4-RATIO](../../public/FSA-2627-H4-RATIO.md) · [FSA-2627-H4-LIMIT](../../public/FSA-2627-H4-LIMIT.md) · [FSA-2627-FAQ-15](../../public/FSA-2627-FAQ-15.md)
