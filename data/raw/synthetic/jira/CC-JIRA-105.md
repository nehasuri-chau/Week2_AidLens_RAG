# CC-JIRA-105 · Unknown adjustment rendered as none

**Synthetic CampusCore Jira defect** · Under investigation
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Disconnect the adjustment feed after a fall withdrawal and open spring preview.

## Mock execution trace · reproduction only

```
feed=unavailable adjusted=false route=answer
```

## Expected behavior and finding

Expected a clarification. A missing response was coerced to false; do not trust the displayed balance.

## Related evidence

[CC-PRD-101](../prds/CC-PRD-101.md) · [CC-MAN-102](../manuals/CC-MAN-102.md) · [FSA-2627-H4-CHANGE](../../public/FSA-2627-H4-CHANGE.md) · [FSA-2627-FAQ-17](../../public/FSA-2627-FAQ-17.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
