# CC-JIRA-404 · Parent PLUS routed to student schedule

**Synthetic CampusCore Jira defect** · Open
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Attach a parent loan and a student loan to one package. Recompute after a student enrollment change.

## Mock execution trace · reproduction only

```
loan=Parent_PLUS student_credits=18 denominator=24 schedule_pct=75
```

## Expected behavior and finding

The parent loan should bypass this schedule. The package-level flag leaked across loans.

## Related evidence

[CC-PRD-401](../prds/CC-PRD-401.md) · [CC-MAN-402](../manuals/CC-MAN-402.md) · [FSA-2627-H4-SCOPE](../../public/FSA-2627-H4-SCOPE.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
