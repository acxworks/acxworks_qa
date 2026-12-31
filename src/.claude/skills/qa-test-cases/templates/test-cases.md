# Test Cases — <TS01> · <scenario title>

| | |
|---|---|
| **Epic** | [<EPIC-KEY> <epic name>](<epic url>) |
| **Scenario** | <TS01> · <scenario title> · Surface: <API · API + UI · Not stated> · Risk: <High · Medium · Low> |
| **Built from** | [<scenarios story key>](<url>) or <file>, read on <date> · User story: <each story read, as a link or file> |
| **Status** | Draft |
| **Approved by** | — |

## Summary

<one sentence on what the scenario does>

| Summary | Count |
|---|---|
| Total test cases | <n> |
| High priority (money, security, personal data, compliance, main task) | <n> |
| Medium priority (secondary paths) | <n> |
| Low priority (unlikely or cosmetic) | <n> |
| On hold | <n> |
| Open questions | <n> |
| Assumptions | <n> |
| UI paths not covered here | <n> |

## Environment

<!-- One item per row; never a list inside a cell. Leave out a table that has no rows. Name a request only when the
scenario or the user story gives it. Special setup: only when a case needs a system to fail, two requests at once, exact
timing or load. One row per trigger. -->

### Setup

| What is needed | Details |
|---|---|
| API base URL | <url or "Not given yet"> |
| <what the request does> | <method and path> |

### Accounts and records

| Type | What is needed |
|---|---|
| <Account · or the kind of record, e.g. Cart, Code> | <one account or record the cases need, in words: "a logged-in customer"; how to make it, if not obvious> |

### Special setup

| Test cases | What is needed |
|---|---|
| <TS01-TC01, TS01-TC02> | <how the failure, timing, load or concurrency case is triggered; if nobody has said how, "Not given yet: a way to …"> |

## Coverage

<!-- Made before the cases are written. One row per API path, input field, rule, limit, role, state and dependency. -->

| Item | Source | Cases |
|---|---|---|
| <group: what> | <R01 · checklist> | <TS01-TC01, TS01-TC02 · Q-01> |
| <group with no path> | — | Not applicable — <reason> |

## Test cases

<!-- One subsection per group that has cases, in this order: Accepted · Refused · Boundary · Permission · State ·
Failure · Quality -->

### <group>

**Given** <starting state for every case in this group>

| ID | Title | Priority | Input | Expected | Covers | Result |
|---|---|---|---|---|---|---|
| TS01-TC01 | <what it proves> | High | <data class; what differs from the Given> | <status · code · "message" · fields · state after> | <path · R01 · Checklist: group – question> | Not run |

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
