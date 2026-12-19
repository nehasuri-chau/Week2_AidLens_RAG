# CC-JIRA-203 · Incomplete import emits a drop

**Synthetic CampusCore Jira defect** · Fixed in 26.3
Direct Loans · Semester programs · 2026–27 · Reproduced on 26.2

## Reproduction

Import grade I for a six-credit course with confirmed attendance and no registration change.

## Mock execution trace · reproduction only

```
grade=I registration=active generated_event=DROP credits_delta=-6
```

## Expected behavior and finding

No drop should exist. Legacy grade mapping treated incomplete as withdrawn.

## Related evidence

[CC-PRD-201](../prds/CC-PRD-201.md) · [CC-MAN-202](../manuals/CC-MAN-202.md) · [CC-REG-209](../tests/CC-REG-209.md) · [FSA-2627-FAQ-18](../../public/FSA-2627-FAQ-18.md) · [FSA-2627-H4-CHANGE](../../public/FSA-2627-H4-CHANGE.md)
