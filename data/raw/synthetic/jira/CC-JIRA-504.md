# CC-JIRA-504 · Single term treated as graduation

**Synthetic CampusCore Jira defect** · Open
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Create a fall-only loan in a four-year program with spring coursework still required. Leave the final-period flag false.

## Mock execution trace · reproduction only

```
terms=1 final=false route=STANDARD
```

## Expected behavior and finding

Term count alone should not select standard proration. The duration shortcut ignored outstanding requirements.

## Related evidence

[CC-PRD-501](../prds/CC-PRD-501.md) · [CC-MAN-502](../manuals/CC-MAN-502.md) · [FSA-2627-H5-PRORATE](../../public/FSA-2627-H5-PRORATE.md) · [FSA-2627-FAQ-14](../../public/FSA-2627-FAQ-14.md) · [FSA-2627-H4-RATIO](../../public/FSA-2627-H4-RATIO.md)
