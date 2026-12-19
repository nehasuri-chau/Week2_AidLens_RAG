# CC-JIRA-503 · Second multiplier on final semester

**Synthetic CampusCore Jira defect** · Fixed in 26.3
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Use a confirmed short final undergraduate period with a supplied standard-prorated ceiling of $2,400. Run recalculation.

## Mock execution trace · reproduction only

```
standard_limit=2400 sor_pct=75 output=1800
```

## Expected behavior and finding

The standard result should remain $2,400 before other constraints. The second multiplier incorrectly removed $600.

## Related evidence

[CC-PRD-501](../prds/CC-PRD-501.md) · [CC-MAN-502](../manuals/CC-MAN-502.md) · [CC-REG-509](../tests/CC-REG-509.md) · [FSA-2627-H5-PRORATE](../../public/FSA-2627-H5-PRORATE.md) · [FSA-2627-FAQ-14](../../public/FSA-2627-FAQ-14.md) · [FSA-2627-H4-RATIO](../../public/FSA-2627-H4-RATIO.md)
