# Knowledge: Writing API test cases for one scenario

A scenario says what is done and which paths must be covered. A test case is one request to
the deployed API with one exact expected response. A tester must be able to run any case from
its row, its group's Given and Environment alone.

## 1 · Sources

| Source | Used for |
|---|---|
| The scenario: Surface, Starting state, Outcome, and its paths: the rows of its What to test · Expected result table | What to test |
| Traceability rows of the R items it covers (exact words) | Every expected result: status, code, message, limit, rule |
| Gaps in the scenarios document that affect it | Open questions carried over, as `Q-nn` |
| The child story an R item cites | Only when the R item's words aren't enough, e.g. a message is cut short |
| The user's answers | An answered `Q-nn` becomes a source: "Answer to Q-nn (<who>)" |

Nothing else: no code, no general product knowledge, no earlier run.

## 2 · API or UI

| Surface | What this skill does |
|---|---|
| `API` | Every path is API. |
| `API + UI` | Only the API part of each path. |
| `UI` | Nothing. Stop: the scenario belongs to UI testing. |
| `Not stated` | Decide path by path, as below. |

A path is **API** when its result is a response or stored data: a status, an error code, fields returned, a record
created or changed, a call to another system. A path is **UI** when its result is only seen on screen: layout, a field
highlighted, focus, navigation, a button disabled, how a message is displayed. One path can have both: the response is
API (a case), the display is UI (Not covered here). Can't tell → ask.

## 3 · Groups and what to test

The scenario's rows have no group label: put each one in the group it fits, in this order. Write a case for every API path in the group first, then ask
the questions in the last column of every input and step. Each "yes" the source can answer, or should, is a case.

| Group | Covers | Ask |
|---|---|---|
| **Accepted** | Every valid way it succeeds | Each allowed value or variant? Optional field present and absent? Every field the outcome promises returned? |
| **Refused** | Bad input and broken rules | Each required field missing, empty, wrong type, wrong format, not an allowed value? Unknown field? Malformed body? Each rule false? Injection text in free-text fields? |
| **Boundary** | Each stated limit | Just below, at, just above each min and max? Zero, negative, very large? Only limits the source states. |
| **Permission** | Who may do it | No credential, wrong one, expired one? A role not allowed? Acting on someone else's data? |
| **State** | What exists before and after | Not found? Already exists? Wrong state for the action? State after success read back? State after failure unchanged? Sent twice? Two at once? |
| **Failure** | Systems it depends on | Each dependency down, returning an error, too slow? What the caller gets, and what state is left? |
| **Quality** | Stated figures | One case per figure (response time, rate limit). No figure, no case. |

A group with no path and no case is shown in Coverage as "Not applicable", with the reason.

## 4 · Writing a case

| Column | Rule |
|---|---|
| ID | `TS01-TC01`, in group order. |
| Title | What it proves: "Password one under the minimum is refused". |
| Priority | High: data, money, security, compliance or the main task. Medium: a secondary path. Low: unlikely or cosmetic. |
| Input | The data class and the one thing that differs from the Given. A literal value only if the source gives it. The operation in the source's words, if it names one. Name accounts and records in words ("an expired code"), as Environment lists them; never a label such as C1. |
| Expected | In order, as far as the source says: status · code · "message" · fields returned or not · state after. Failures also say what must not happen (no token, no record). |
| Covers | The group, the path in a few words, and the R item it tests, chosen from the scenario's Requirements: `Refused: password rules · R03`. |
| Result | `Not run`. Filled in when the case is run. |

## 5 · When the source is silent

| Use | When | Written |
|---|---|---|
| Assumption `A-nn` | A wrong guess would not change the verdict in a way that matters | `[A-nn]` in the expected result; under Assumptions: what, why, if wrong |
| Open question `Q-nn` | The answer changes an expected result, a severity or what ships; or sources conflict; or the path's expected result is `Not stated in the epic` | `To confirm [Q-nn]` in the expected result; under Open questions: question, why it matters, who can answer, risk, cases |

The case is still written; it can't pass or fail until its `Q-nn` is answered. Ask at most 5 at a time, highest risk
first.

## 6 · Checks before showing the draft

1. Every API path of the scenario has a case or a `Q-nn`; every UI path is in Not covered here.
2. Every group has cases or is Not applicable with a reason; the §3 questions were asked.
3. Every expected result is exact; every unsourced part is tagged `[A-nn]` or `To confirm [Q-nn]`.
4. Nothing invented: no endpoint, status, code, message, limit or value outside the sources.
5. Every case's Covers names a path and an R item.
6. IDs run `TS01-TC01` onward with no gap or repeat.
7. Coverage has no empty row.
