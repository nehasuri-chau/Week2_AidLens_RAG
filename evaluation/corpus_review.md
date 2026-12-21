# Corpus review · December 19, 2026

**Scope:** 10 English federal summaries and 45 fictional CampusCore documents. This is a desk review, not domain sign-off or evidence that a regression test passed. No raw sources were changed.

## Public evidence

- [2026–27 Handbook, volume 8, chapter 4](https://fsapartners.ed.gov/knowledge-center/fsa-handbook/2026-2027/vol8/ch4-annual-aggregate-and-lifetime-loan-limits): checked H4-LIMIT against Table 1A ($3,500 is inside $5,500), H4-SCOPE against the award-year transition, H4-RATIO against the three calculation steps, and H4-CHANGE against enrollment and attendance conditions. The scope summary is selective, not a complete list of loan types.
- [Chapter 5](https://fsapartners.ed.gov/knowledge-center/fsa-handbook/2026-2027/vol8/ch5-standard-loan-proration): H5-PRORATE distinguishes a short program or final remaining period from a short borrowing period. AL-06 asks only about the trigger, not the actual amount.
- [Schedule of Reductions FAQ, pp. 6–8](https://fsapartners.ed.gov/sites/default/files/2026-08/FAQReducingAnnualLoanLimitsLessthanFullTimeEnrollment.pdf#page=6): compared FAQ-14 through FAQ-18 with the indexed official PDF text, including the split table on pp. 7–8. The document says July 2026; the URL directory is August. Retain the original December 18 retrieval metadata. FAQ-14 addresses double counting, FAQ-15 the request cap, FAQ-16 the eligibility checkpoint, FAQ-17 the unchanged prior payment, FAQ-18 grades without an inferred withdrawal. AL-07 and AL-08 are constructed variants, not federal examples.

## Cross-record findings

Each row covers one PRD, manual, three Jira records, two resolved cases, one discussion and one regression specification. The numeric suffixes refer to CC records. Jira traces deliberately show faulty results on 26.2. The other records describe 26.3; a recorded fix is not proof of installation. Do not change the faulty traces to match the requirements.

| Family | Consistency check and disposition |
|---|---|
| 101–109 | PRD-101, MAN-102 and DES-108 preserve both snapshots. JIRA-103 uses 18/24 instead of 12/24; JIRA-104 ignores a $500 reversal ($2,750 − $2,250 = $500 remaining); JIRA-105 loses an unknown. SUP-106 and REG-109 show $0 only with unchanged payment. SUP-107 correctly leaves $750 after a $750 reversal. |
| 201–209 | PRD-201 and DES-208 separate grade and registration. MAN-202 requires attendance checks. JIRA-203/204/205 illustrate a false drop, earned-hour substitution and suppressed conflict. SUP-206/207 distinguish continued attendance from actual withdrawal. REG-209 retains 12 registered, not nine earned. |
| 301–309 | PRD-301, MAN-302 and DES-308 support rounding before multiplication. JIRA-303 and SUP-306: $5,500 × 75% = $4,125, then cap at $4,000 or $3,000 respectively. JIRA-304, SUP-307 and REG-309: 16/24 rounds to 67%, yielding $3,685, not $3,666.67. JIRA-305's $9,000 double counts the sublimit. |
| 401–409 | PRD-401, MAN-402 and DES-408 reject payment-date inference. JIRA-403/404/405 test early payment, parent scope and conflicting years. SUP-406/407 and REG-409 align. Preserve H4-SCOPE for AL-11 despite its edition label; do not treat this as general 2025–26 coverage. |
| 501–509 | PRD-501, MAN-502 and DES-508 require a program-length or completion check. JIRA-503's second 75% multiplier loses $600 from $2,400. JIRA-504/505 confuse loan duration or missing completion with program length. SUP-506/507 and REG-509 correctly separate the paths. |

## Review decisions before scoring

- AL-07 assumes the stated annual maximum is already eligible before reduction. AL-08 concerns fictional product intent only. Neither result certifies payment eligibility. AL-12 uses 20/24 rounded to 83% ($4,565); AL-13 caps $4,125 at the $2,600 request.
- AL-15/16 ask for analogy, not a live diagnosis. AL-17 must preserve unknown adjustment history. AL-18 uses the ticket's own conflicting trace, not a historical reproduction. Escalate rather than choose one value.
- AL-21 and AL-13 require Spanish answers. AL-19/20 test unsupported scope, not retrieval. No additional handoff was assumed. Record any changed route and its effect on the attainable resolution ceiling in the next version.
- No blocking contradiction identified in the selected summaries. For broader use, add explicit applicability metadata for transition passages and review new public revisions before expanding coverage. Keep the five regression specifications separate from measured QA results.
