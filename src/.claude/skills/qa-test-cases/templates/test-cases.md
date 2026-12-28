# Test Cases — <TS01> · <scenario title>

| | |
|---|---|
| **Epic** | [<EPIC-KEY> <epic name>](<epic url>) |
| **Scenario** | <TS01> · <scenario title> · Surface: <API · API + UI · Not stated> · Risk: <High · Medium · Low> |
| **Built from** | [<QA story key>](<url>) or <file>, read on <date> · <child stories opened, and why> |
| **Status** | Draft |
| **Approved by** | — |

## Summary

<one sentence on what the scenario does>
<n> cases (<n> High · <n> Medium · <n> Low) · <n> open questions · <n> assumptions · <n> UI paths not covered here.

## Environment

| Need | Value | Owner |
|---|---|---|
| API base URL | <url or "Needed"> | <owner> |
| Test data | <each account or record the cases need, in words: "a logged-in customer", "an expired code"> | qa-test-data |
| <other needs: a way to make a dependency fail, …> | <how, or "Needed"> | <owner> |

## Test cases

<!-- One subsection per group that has cases, in this order: Accepted · Refused · Boundary · Permission · State ·
Failure · Quality -->

### <group>

**Given** <starting state for every case in this group>

| ID | Title | Priority | Input | Expected | Covers | Result |
|---|---|---|---|---|---|---|
| TS01-TC01 | <what it proves> | High | <data class; what differs from the Given> | <status · code · "message" · fields · state after> | <path · R01> | Not run |

## Assumptions

| ID | Assumption | If wrong | Cases |
|---|---|---|---|

## Open questions

| ID | Question | Why it matters | Who can answer | Risk | Cases |
|---|---|---|---|---|---|

## Not covered here

| Path or check | Why |
|---|---|
| <path> | UI only: <what is seen on screen> |

## Coverage

| Path or group | Cases |
|---|---|
| <path type: what> · <R01> | <TS01-TC01, TS01-TC02> |
| <group with no path> | Not applicable — <reason> |

## Change log

| Date | Change | By |
|---|---|---|
| <date> | v1 — initial test cases | <who> |
