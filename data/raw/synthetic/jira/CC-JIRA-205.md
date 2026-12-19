# CC-JIRA-205 · Attendance conflict suppressed by grade sync

**Synthetic CampusCore Jira defect** · Under investigation
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Load a cessation notice and an active registration for the same course. Import an incomplete after the notice.

## Mock execution trace · reproduction only

```
attendance=ceased registration=active grade=I review=false
```

## Expected behavior and finding

The unresolved conflict should remain visible. Grade sync cleared the review marker.

## Related evidence

[CC-PRD-201](../prds/CC-PRD-201.md) · [CC-MAN-202](../manuals/CC-MAN-202.md) · [FSA-2627-FAQ-18](../../public/FSA-2627-FAQ-18.md) · [FSA-2627-H4-CHANGE](../../public/FSA-2627-H4-CHANGE.md)
