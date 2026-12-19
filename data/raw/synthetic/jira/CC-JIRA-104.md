# CC-JIRA-104 · Posted reversal ignored by balance cache

**Synthetic CampusCore Jira defect** · Open
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Post a $500 reversal against $2,750 before spring review. The revised cap is $2,750. Run preview before cache refresh.

## Mock execution trace · reproduction only

```
ledger_net=2250 trace_paid=2750 remaining=0
```

## Expected behavior and finding

Expected $500 remaining under the cap. The trace and ledger disagree; preserve both and escalate.

## Related evidence

[CC-PRD-101](../prds/CC-PRD-101.md) · [CC-MAN-102](../manuals/CC-MAN-102.md) · [FSA-2627-H4-CHANGE](../../public/FSA-2627-H4-CHANGE.md) · [FSA-2627-FAQ-17](../../public/FSA-2627-FAQ-17.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
