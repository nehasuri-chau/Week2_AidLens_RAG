# CC-JIRA-403 · June payment selects prior rules

**Synthetic CampusCore Jira defect** · Fixed in 26.3
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Start a 2026–27 semester loan on June 1, 2026 and post on June 15. Run the date-based importer.

## Mock execution trace · reproduction only

```
award_year=2026-27 payment=2026-06-15 selected=2025-26
```

## Expected behavior and finding

Expected the 2026–27 rule set. The importer derived the year from payment date.

## Related evidence

[CC-PRD-401](../prds/CC-PRD-401.md) · [CC-MAN-402](../manuals/CC-MAN-402.md) · [CC-REG-409](../tests/CC-REG-409.md) · [FSA-2627-H4-SCOPE](../../public/FSA-2627-H4-SCOPE.md) · [FSA-2627-FAQ-16](../../public/FSA-2627-FAQ-16.md)
