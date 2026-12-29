# Knowledge: Writing API test cases for one scenario

A scenario says what is done and which paths must be covered. A test case proves one
condition against the deployed API, with one exact expected result. A tester must be able to run any case from its row, its group's Given and Environment alone.

## 1 · Sources

| Source | Used for |
|---|---|
| The scenario: Surface, Starting state, Outcome, and its paths: the rows of its What to test · Expected result table | What to test |
| Traceability rows of the R items it covers (exact words) | Expected results: status, code, message, limit, rule |
| API contract or sample request/response payloads, if supplied | Operation, fields, types, required or optional, status codes, error shape |
| Gaps in the scenarios document that affect it | Open questions carried over, as `Q-nn` |
| The child story an R item cites | Only when the R item's words aren't enough, e.g. a message is cut short |
| The user's answers | An answered `Q-nn` becomes a source: "Answer to Q-nn (<who>)" |

The contract and an R item disagree → an open question. Nothing else is a source: no code, no general product
knowledge, no earlier run.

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

This checklist is the team's written test policy. The scenario's rows have no
group label: put each one in the group it fits, in this order. Every API
path gets a case first; then ask the questions in the last column.

**Depth follows risk.** For the inputs of a high-risk path (money, security, personal data, compliance, the main task),
ask every question. For other inputs: missing, wrong type and stated limits only.

| Group | Covers | Ask |
|---|---|---|
| **Accepted** | Every valid way it succeeds | Each allowed value or variant? Optional field present and absent? Every field the outcome promises returned? |
| **Refused** | Bad input and broken rules | Each required field missing or empty? Each field, required or optional, of the wrong type, wrong format, not an allowed value? Unknown field? Malformed body? Each rule false? Injection text in free-text fields? |
| **Boundary** | Each stated limit | Just below, at, just above each min and max? Zero, negative, very large? Only stated limits; the fields with no stated limit go in one open question. |
| **Permission** | Who may do it | No credential, wrong one, expired one? A role not allowed? Acting on someone else's data? |
| **State** | What exists before and after | Not found? Already exists? Wrong state for the action? State after success read back? State after failure unchanged? Sent twice? Two at once? |
| **Failure** | Systems it depends on | Each dependency down, returning an error, too slow? What the caller gets, and what state is left? Environment says how each failure is triggered; nobody knows → open question. |
| **Quality** | Stated figures | One case per figure (response time, rate limit). No figure, no case. |

A group with no path and no case is shown in Coverage as "Not applicable", with the reason.

## 4 · Writing a case

| Column | Rule |
|---|---|
| ID | `TS01-TC01`. First draft: in group order. After that, a new case takes the next free number. |
| Title | What it proves: "Password one under the minimum is refused". |
| Priority | High: money, security, personal data, compliance or the main task. Medium: a secondary path. Low: unlikely or cosmetic. |
| Input | The data class and what differs from the Given. A literal value only if a source gives it. Name accounts and records in words ("an expired code"), as Environment lists them; never a label such as C1. |
| Expected | In order, as far as the sources say: status · code · "message" · fields returned or not · state after. A failure also says what must not happen: the reverse of the scenario's Outcome (no token, no record). |
| Covers | The group, the path in a few words and the R item it tests, chosen from the scenario's Requirements (`Refused: password rules · R03`), a contract rule (`Contract: code is a string`), or `Checklist: <group> – <question>`. A checklist source justifies the case, never its expected result. |
| Result | `Not run`. Filled in when the case is run. |

- A case proves one condition. It may need setup or follow-up requests (sent twice, read back).
- Inputs may share a case only if they test the same field and rule with the same expected result. Each input becomes
  its own data row (`TS01-TC01-D01`), and the case passes only if every row passes.

## 5 · When the source is silent

| Use | When | Written |
|---|---|---|
| Open question `Q-nn` | The unknown affects a high-risk result, a status, a code, a message or a limit; or sources conflict; or the path's expected result is `Not stated in the epic` | `To confirm [Q-nn]` in the expected result; under Open questions: question, why it matters, who can answer, risk, cases |
| Assumption `A-nn` | Any other low-risk detail (persona, *How you label what you don't know*) | `[A-nn]` in the expected result; under Assumptions: what, why, if wrong |

- Ask once per behaviour, not once per case: "What do all validation failures return?" is one `Q-nn` covering every
  such case.
- A case with `To confirm` can't pass until its `Q-nn` is answered, but it fails if a known part is wrong, such as a
  token being returned.
- Ask at most 5 at a time, highest risk first.

## 6 · Checks before showing the draft

1. The coverage list was made before writing; every item on it has a case, a `Q-nn` or a reason.
2. Every API path has a case or a `Q-nn`; every UI path is in Not covered here.
3. Every group has cases or is Not applicable with a reason; depth follows risk.
4. Every expected result is exact; every unsourced part is tagged `[A-nn]` or `To confirm [Q-nn]`.
5. Nothing invented: no endpoint, status, code, message, limit or value outside the sources.
6. Every input field the sources name has a wrong-type case.
7. Every case's Covers names a path and R item, a contract rule, or a checklist question.
8. IDs are stable; new ones take the next free number.
9. Coverage has no empty row.

## 7 · Worked example

> Scenario TS02 "Customer applies a discount code". R01: an active code → 200 with `discountAmount` and `newTotal`.
> R02: a code is 6–12 letters and numbers, otherwise 400 `INVALID_CODE_FORMAT`, "Enter a valid discount code." R05:
> below the minimum spend → 422 `MIN_SPEND_NOT_MET`, "Spend £<min> or more to use this code." R15: discounts are
> calculated by the Pricing service. Contract: `POST /cart/{cartId}/discount`, body `code` (string, required).

**Given** A logged-in customer has a cart above the active code's minimum spend, with no code applied.

| ID | Title | Priority | Input | Expected | Covers | Result |
|---|---|---|---|---|---|---|
| TS02-TC01 | Active code applies | High | The active code | 200 · `discountAmount` and `newTotal` present | Accepted: active code · R01 | Not run |
| TS02-TC05 | Below minimum spend | High | The active code; the cart 1p below its minimum spend | 422 · `MIN_SPEND_NOT_MET` · "Spend £<the code's minimum> or more to use this code." · no `discountAmount` | Refused: minimum spend · R05 | Not run |
| TS02-TC09 | Code of the wrong type | Medium | `code` sent as a number | To confirm [Q-01] · no `discountAmount` | Checklist: Refused – wrong type · Contract: code is a string | Not run |
| TS02-TC11 | 5 characters (min − 1) | Medium | A 5-character code | 400 · `INVALID_CODE_FORMAT` · "Enter a valid discount code." · no `discountAmount` | Boundary: code length · R02 | Not run |
| TS02-TC12 | 6 characters (min) | Medium | An active 6-character code | 200 · as TC01 | Boundary: code length · R02, R01 | Not run |
| TS02-TC22 | Pricing service down | High | The active code; Pricing stopped (Environment) | To confirm [Q-02] · no `discountAmount` | Failure: Pricing · R15 | Not run |

- Q-01 (Architect): what do requests that break the contract's types return? Covers every wrong-type case.
- Q-02 (Architect): what does apply return when the Pricing service is down, and after what timeout?
