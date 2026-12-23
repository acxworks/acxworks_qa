# Test Cases — <unit name>

| | |
|---|---|
| **Project** | <project id> — <project name> |
| **Capability** | <capability id> — <capability name> |
| **Unit** | <unit id> — <unit slug> |
| **Type** | <API · UI · API + UI> |
| **Built from** | <contracts/openapi.yaml and each design and task file, with its version or commit> |
| **Status** | Draft |
| **Approved by** | — |

## Summary

<one sentence on what the unit does>
<n> API cases · <n> UI cases. <n> blocked. <n> gaps.

> **How to run this.** Run against a deployed environment (see Environment), never a developer machine. Each
> group's **Given** is the starting state for every case in it. Record Pass / Fail / Blocked in Result, with
> evidence (response, screenshot) and a defect link for each Fail.

## Environment

| Need | Value | Source / owner |
|---|---|---|
| API base URL (QA) | <url or "Needed"> | <API §2 · or owner> |
| UI URL (QA) | <url or "Needed"> | <owner> |
| Browsers and devices | <as named, or "Needed"> | <source · or owner> |
| Log access | <how, or "Needed"> | <owner> |
| Making the API unavailable | <how, or "Needed"> | <owner> |

## Error codes

| Code | Status | Message |
|---|---|---|
| `<CODE>` | <status> | "<message>" |

## 1 · API test cases

<!-- One subsection per group, only the groups this unit has: Accepted · Refused · Entry rule boundaries ·
Headers and error body · Logs · Performance -->

### <group>

**Given** <starting state>

| ID | Title | Input | Expected | Covers | Source | Result |
|---|---|---|---|---|---|---|
| TA01 | <title> | `<request>` | <exact expected> | <IDs> | <task · design §> | Not run |

## 2 · UI test cases

<!-- One subsection per group, only the groups this unit has: Accepted · Refused · Clear · Screen states ·
Edge cases · Responsive · Keyboard and accessibility -->

### <group>

**Given** <starting state>

| ID | Title | Steps | Expected | Covers | Source | Result |
|---|---|---|---|---|---|---|
| TU01 | <title> | 1. … 2. … | <exact expected> | <IDs> | <task · design §> | Not run |

## Blocked

| Cases | Waiting on | Owner |
|---|---|---|

## Gaps

| Gap | Where | Fixed by |
|---|---|---|

## Not tested by QA

- <internal item> — covered by <task> unit tests.

## Traceability

| Requirement / design item | API cases | UI cases |
|---|---|---|

## Change log

| Date | Change | By |
|---|---|---|
| <date> | v1 — initial test cases | <who> |
