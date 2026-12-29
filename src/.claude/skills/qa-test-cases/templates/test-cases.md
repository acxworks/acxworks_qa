# Test Cases — <TS01> · <scenario title>

| | |
|---|---|
| **Epic** | [<EPIC-KEY> <epic name>](<epic url>) |
| **Scenario** | <TS01> · <scenario title> · Surface: <API · API + UI · Not stated> · Risk: <High · Medium · Low> |
| **Built from** | [<scenarios story key>](<url>) or <file>, read on <date> · Contract: <file, or "none — user chose to go on without"> · <child stories opened, and why> |
| **Status** | Draft |
| **Reviewed by** | — <qa-test-case-reviewer, date, verdict> |
| **Approved by** | — |

## Summary

<one sentence on what the scenario does>
<n> cases (<n> High · <n> Medium · <n> Low) · <n> on hold · <n> open questions · <n> assumptions · <n> UI paths not
covered here.

## Environment

| Need | Value | Owner |
|---|---|---|
| API base URL | <url or "Needed"> | <owner> |
| Test data | <each account or record the cases need, in words: "a logged-in customer", "an expired code"> | qa-test-data |
| <how each failure or concurrency case is triggered> | <how, or "Needed"> | <owner> |

## Coverage

<!-- Made before the cases are written. One row per API path, input field, rule, limit, role, state and dependency. -->

| Item | Source | Cases |
|---|---|---|
| <path type: what> | <R01 · contract rule · checklist> | <TS01-TC01, TS01-TC02 · Q-01> |
| <group with no path> | — | Not applicable — <reason> |

## Test cases

<!-- One subsection per group that has cases, in this order: Accepted · Refused · Boundary · Permission · State ·
Failure · Quality -->

### <group>

**Given** <starting state for every case in this group>

| ID | Title | Priority | Input | Expected | Covers | Result |
|---|---|---|---|---|---|---|
| TS01-TC01 | <what it proves> | High | <data class; what differs from the Given> | <status · code · "message" · fields · state after> | <path · R01 · contract rule · Checklist: group – question> | Not run |

## Assumptions

| ID | Assumption | If wrong | Cases |
|---|---|---|---|

## Open questions

| ID | Question | Why it matters | Who can answer | Risk | Cases on hold |
|---|---|---|---|---|---|

## Not covered here

| Path or check | Why |
|---|---|
| <path> | UI only: <what is seen on screen> |

## Change log

| Date | Change | By |
|---|---|---|
| <date> | v1 — initial test cases | <who> |
