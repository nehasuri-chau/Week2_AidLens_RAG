# CC-JIRA-505 · Short program bypassed by blank completion field

**Synthetic CampusCore Jira defect** · Under investigation
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Configure an undergraduate program shorter than its academic year and leave the expected completion date blank.

## Mock execution trace · reproduction only

```
short_program=true completion=null route=SOR
```

## Expected behavior and finding

Program length already selects standard proration. A null date incorrectly bypassed that check.

## Related evidence

[CC-PRD-501](../prds/CC-PRD-501.md) · [CC-MAN-502](../manuals/CC-MAN-502.md) · [FSA-2627-H5-PRORATE](../../public/FSA-2627-H5-PRORATE.md) · [FSA-2627-FAQ-14](../../public/FSA-2627-FAQ-14.md) · [FSA-2627-H4-RATIO](../../public/FSA-2627-H4-RATIO.md)
