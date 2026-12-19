# AidLens evidence library

The corpus contains 55 records: 10 public guidance summaries and 45 fictional CampusCore records. Only the public sources describe federal guidance. CampusCore versions, defects, resolutions and traces are invented for this project.

## CampusCore investigation paths

Start with a requirement for intended behavior or a manual for troubleshooting. Each manual links to three Jira reproductions. Each requirement links to one design decision and one regression specification. Two historical cases per topic illustrate similar symptoms.

| Scenario | Requirement | Manual | Support tickets |
|---|---|---|---|
| Withdrawal after disbursement | [Requirement](raw/synthetic/prds/CC-PRD-101.md) | [Manual](raw/synthetic/manuals/CC-MAN-102.md) | [Case A](raw/synthetic/tickets/CC-SUP-106.md), [Case B](raw/synthetic/tickets/CC-SUP-107.md) |
| Grades versus enrollment | [Requirement](raw/synthetic/prds/CC-PRD-201.md) | [Manual](raw/synthetic/manuals/CC-MAN-202.md) | [Case A](raw/synthetic/tickets/CC-SUP-206.md), [Case B](raw/synthetic/tickets/CC-SUP-207.md) |
| Annual limits and rounding | [Requirement](raw/synthetic/prds/CC-PRD-301.md) | [Manual](raw/synthetic/manuals/CC-MAN-302.md) | [Case A](raw/synthetic/tickets/CC-SUP-306.md), [Case B](raw/synthetic/tickets/CC-SUP-307.md) |
| Award-year and loan-type routing | [Requirement](raw/synthetic/prds/CC-PRD-401.md) | [Manual](raw/synthetic/manuals/CC-MAN-402.md) | [Case A](raw/synthetic/tickets/CC-SUP-406.md), [Case B](raw/synthetic/tickets/CC-SUP-407.md) |
| Standard proration versus reduction | [Requirement](raw/synthetic/prds/CC-PRD-501.md) | [Manual](raw/synthetic/manuals/CC-MAN-502.md) | [Case A](raw/synthetic/tickets/CC-SUP-506.md), [Case B](raw/synthetic/tickets/CC-SUP-507.md) |

The Jira version identifies the reproduction build, not every affected version. A fix status is not proof of deployment. A mock trace only describes its own reproduction, never a new case. Compare the [posted reversal mismatch](raw/synthetic/jira/CC-JIRA-104.md) with the [reconciled reversal](raw/synthetic/tickets/CC-SUP-107.md). Check the active case's ledger, version and trace before attributing a defect.

The five regression specifications are proposed tests, not execution results or the independent 20-case evaluation. Do not infer missing coverage from a search miss. Synthetic records use local paths instead of URLs; related IDs are navigation aids, not proof.

## Public sources

The [manifest](source_manifest.json) lists ten English summaries of Federal Student Aid guidance from three publications. Each path is relative to the repository root. Use the source ID for citations and the URL and section to review the original. The FAQ is dated July 2026 despite its August upload path. The award year marks this corpus snapshot, not a statutory expiration date.

Index only manifest-listed records under raw/. Keep this note and evaluation cases out of retrieval. Recheck the linked sections before refresh; preserve older versions for historical questions. These summaries do not establish how a vendor system behaved.

## Review the demo

Compare [FAQ 17](raw/public/FSA-2627-FAQ-17.md) with pages 7–8 of the original. Confirm the period, annual ceiling, full-time denominator and net amount already disbursed. If adjustment history is unknown, ask whether fall was adjusted and, if so, what amount remains paid. Do not reuse the zero result if inputs differ. For an incomplete, check [FAQ 18](raw/public/FSA-2627-FAQ-18.md) and [attendance conditions](raw/public/FSA-2627-H4-CHANGE.md) instead of assuming a withdrawal.
