# <Scenarios Review · Test Cases Review>: <epic key and name, or document name>

| | |
|---|---|
| **Verdict** | **<Complete · Complete with gaps · Not complete>**: <the reason in one sentence> |
| **Approval** | <Not approved · Approved by @<GitHub handle> on <date>> |
| **Scenarios** | <file, link or "pasted text"> · <status> |
| **Test cases** | <every file or link> · <status · or "Not part of this review"> |
| **Requirements** | <source · or "Not supplied: whether a scenario is missing was not checked"> |
| **Not reviewed** | <scenarios out of scope, or "None"> |
| **Reviewed on** | <date> |

## Summary

<n> scenarios · <n> test cases · <n> expected checks: <n> covered, <n> partly, <n> missing, <n> open, <n> excluded.
<n> findings: <n> High, <n> Medium, <n> Low.

| Scenario | Status | Test cases | Checks covered | Findings |
|---|---|---|---|---|
| <TS01> · <title> | <Covered · Partly · Missing · Open · Excluded> | <n> | <n of n> | <F01, F03 · or None> |

## Findings

<!-- Most severe first. If there are none, write "None". -->

| ID | Severity | Type | Where | What is wrong | What to add or change |
|---|---|---|---|---|---|
| F01 | <High · Medium · Low> | <type> | <scenario · path · cases> | <with the source quoted> | <condition to test, and the source of its expected result> |

## Still untested

<!-- Open and Excluded checks, and Medium findings the approver has accepted. The reason is filled in at approval. -->

| Check or finding | Why | Who can resolve it | Approver's reason |
|---|---|---|---|
| <C07 · what> | <Open: question · Excluded: stated reason> | <who> | <— · or the reason, with the other epic's key> |

## Requirements to scenarios

<!-- Leave this section out if the requirements weren't supplied. -->

| Requirement | Source | Covered by |
|---|---|---|
| "<exact words>" | <issue key or document section> | <scenario and path · Out of scope · F02> |

## Coverage

<!-- One subsection per scenario in scope. -->

### <TS01> · <title>

| ID | Expected check | Source | Status | Proved by |
|---|---|---|---|---|
| C01 | <the condition and what must be true> | <the path or requirement in words · "implied by …"> | <status> | <case IDs or scenario rows, or the finding> |

Nothing to check for: <what, in plain words: reason>

## Resolved since the last review

<!-- Leave this section out of a first review. -->

| Finding | Resolved by |
|---|---|

## Change log

| Date | Change |
|---|---|
| <date> | First review |
| <date> | <Approved by @<handle> · Not approved: reason> |
