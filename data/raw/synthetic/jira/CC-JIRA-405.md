# CC-JIRA-405 · Conflicting years silently resolved

**Synthetic CampusCore Jira defect** · Under investigation
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Import an origination year of 2026–27 and servicing year of 2025–26 for the same loan.

## Mock execution trace · reproduction only

```
origin=2026-27 servicing=2025-26 selected=2026-27 review=false
```

## Expected behavior and finding

Expected review rather than automatic selection. The last imported record won.

## Related evidence

[CC-PRD-401](../prds/CC-PRD-401.md) · [CC-MAN-402](../manuals/CC-MAN-402.md) · [FSA-2627-H4-SCOPE](../../public/FSA-2627-H4-SCOPE.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
