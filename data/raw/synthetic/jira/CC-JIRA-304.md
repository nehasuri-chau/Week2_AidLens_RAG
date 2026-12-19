# CC-JIRA-304 · Fraction multiplied before rounding

**Synthetic CampusCore Jira defect** · Open
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Use 16 of 24 credits and a $5,500 maximum. Compare batch detail with the interactive result.

## Mock execution trace · reproduction only

```
fraction=0.666667 display_pct=67 batch_limit=3666.67
```

## Expected behavior and finding

Expected $3,685 from 67%. Batch multiplied by the unrounded fraction.

## Related evidence

[CC-PRD-301](../prds/CC-PRD-301.md) · [CC-MAN-302](../manuals/CC-MAN-302.md) · [FSA-2627-H4-RATIO](../../public/FSA-2627-H4-RATIO.md) · [FSA-2627-H4-LIMIT](../../public/FSA-2627-H4-LIMIT.md) · [FSA-2627-FAQ-15](../../public/FSA-2627-FAQ-15.md)
