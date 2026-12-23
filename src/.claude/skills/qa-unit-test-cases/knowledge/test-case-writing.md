# Knowledge: Writing QA test cases for one unit

How to turn a unit's API contract (`contracts/openapi.yaml`), design files (`api-design.md`, `ui-design.md`) and
task files (`api-tasks.md`, `ui-tasks.md`) into `test-cases.md`: the cases a QA Engineer runs against a **deployed** environment, through the
API and the screen. The design says what must happen; the task files already lay out every case row by row.
QA turns those rows into cases a tester can run without the developer, and adds the checks only a deployed system
can show (environment, failure of the API, browsers, screen sizes, logs).

**Sources.** Cases are built from the unit's `contracts/openapi.yaml`, its design files and its task files.
`requirements.md` is opened only for a reason in §1 and is never the source of a case on its own. `intent.md`, the
code and any earlier run's cases are not read.

**The contract sets the API boundary.** For an API, `openapi.yaml` is what Engineering builds and verifies against,
so it decides every request and response the API cases use: the operations (method and path), parameter and field
names, request and response schemas, status codes, examples and error codes. The design and tasks add what a
contract doesn't hold: AC rows and their outcomes, exact messages when the contract has none, headers behaviour,
logs, service levels, and everything on the screen. Where two disagree at the boundary, the order is
`openapi.yaml` → `api-design.md` → task: the case follows the first, and the disagreement is a Gap for
`architect-unit-design`. A unit with no `openapi.yaml` (designed before it was mandatory) is built from API §3–§5,
and Built from says so.

**Two readers.** A QA lead reads the Summary, Environment and Traceability and knows what is covered. A tester
runs any one case from what its row and its group's Given say, without opening other documents.

**Write each fact once.** An error message lives only in the Error codes table; an environment need only in
Environment; a blocked item only in Blocked. Cases cite them.

**Terms.**
- "API §n", "UI §n": sections of `api-design.md` / `ui-design.md`, numbered as in those files.
- "OAS `<METHOD> <path>` …": a part of `openapi.yaml`, e.g. `OAS POST /orders 400 example "qtyZero"`,
  `OAS schema CreateOrderRequest.qty`.
- Task IDs as in the task files: **B01…** (API), **F01…** and **E01…** (UI).
- Requirement IDs as the task files cite them: **FR-nn**, **AC-nn**, a decision-table row `AC-nn/<Case>`,
  **BR-nn**, error codes exactly as in API §5, decisions **D-nn**, clarifications **Q-nn**.
- Test case IDs: **TA01…** API, **TU01…** UI. Stable: a later revision never renumbers; a removed case is
  struck through with the reason.

## 0 · Which sections

The unit's Type (task file header) decides the sections.

| Type | Reads | Writes in test-cases.md |
|---|---|---|
| `API` | `openapi.yaml`, `api-design.md`, `api-tasks.md` | API test cases |
| `UI` | `ui-design.md`, `ui-tasks.md`, the providing unit's `openapi.yaml` and `api-design.md` | UI test cases |
| `API + UI` | all four | API test cases, then UI test cases |

For `API + UI`, every AC row is tested **through both surfaces**: once as an API request, once on the screen.
They prove different things (the service's answer; the screen showing it), so neither replaces the other.

## 1 · Inputs

| Input | Where it comes from | Required? |
|---|---|---|
| The unit record | `workitem_get(<unit-id>)` | Yes. Status `designed`, `ready` or `handed-off`. |
| The tracker | `tracker_get(<unit-id>)` | Yes. `architect-unit-tasks` signalled `success` or `warning`. |
| API contract | `artifact_get(<unit-id>, "contracts/openapi.yaml")`; locally `<unit folder>/contracts/openapi.yaml` (PM repo) or `specs/<unit-id>/openapi.yaml` (engineering repo) | Yes for `API` and `API + UI` (and the providing unit's, for `UI`). Missing → not blocking: API cases from API §3–§5, a Gap for `architect-unit-design`, and Built from says so. |
| Design files | `artifact_get(<unit-id>, "api-design.md")` / `"ui-design.md"` per Type | Yes. Stop if one the Type needs is missing. |
| Task files | `artifact_get(<unit-id>, "api-tasks.md")` / `"ui-tasks.md"` per Type | Yes. Stop if one the Type needs is missing. |
| Requirements | `artifact_get(<unit-id>, "requirements.md")` | Only when needed, for one of: **(a)** a task row cites an AC row without its input or outcome; **(b)** neither the task fixtures nor the design give a starting state (Setup) for a group; **(c)** the design and the tasks disagree on an AC value, and the Gap must say which one the requirement supports. Each use is named in Built from with its reason. Never a source of a case on its own. |
| Providing unit's API design | `artifact_get(<providing-unit-id>, "api-design.md")` | Yes, for type `UI`. |
| Local copies | file paths, or a folder holding them, that the user gives: the PM repo's `<PROJECT>/<Cnnn>/<Unnn>/`, or an engineering repo's `specs/<unit-id>/` (older branches: `specs/api/`, `specs/ui/`) | Used only when the SoR tools aren't available; only the contract, design and task files are taken from the folder (never intent or the code). Say so, with the folder and commit, in the header Built from row. |

## 2 · Preconditions

| Check | If it fails |
|---|---|
| The task files' Status is `Approved` (a "— … blocked by …" suffix is fine) | `blocking`. Tasks must be approved first (`architect-unit-tasks`). |
| Every AC the design files cite has its rows, with input and outcome, in a task file's Unit test or End-to-end table | `blocking`. Return to `architect-unit-tasks`. |
| Every error code in API §5 is in the api-tasks.md Error codes table, with the same message | `blocking`. Return to `architect-unit-tasks`. |
| Every expected message in UI §4 / §8 matches API §5 word for word | `blocking`. Return to `architect-unit-design`. |
| `openapi.yaml` is OpenAPI 3.x, parses, and holds every operation API §2 lists | `blocking`. Return to `architect-unit-design`. |
| Each operation's error codes in `openapi.yaml` and in API §5 are the same set | Not blocking: cases follow `openapi.yaml`; each difference is a Gap for `architect-unit-design`. |

Report every failed check, not just the first. Test cases never repair the design or the tasks.

## 3 · Source map: openapi.yaml + api-design.md + api-tasks.md → API test cases

Each API case is one request to the deployed service and one exact expected response. Every request is written in
the contract's shape (its path, method, parameter and field names, content type), whichever row it comes from.

**From `openapi.yaml`:**

| Contract part | Group | What it becomes |
|---|---|---|
| Each operation (`<METHOD> <path>`) | Accepted | At least one case; the AC rows below supply the inputs. |
| Each request example (`requestBody` `example`/`examples`, parameter examples) with its response example | Accepted / Refused | One case per example not already an AC row: the request exactly as the example; the expected status and body from the matching response example (same example name, or the response the example's description names). |
| Response schema of each success status | Every accepted case | The expected fields: `required` fields present with the case's values; `additionalProperties: false` → exactly those fields. A value the contract leaves open (generated id, timestamp, `format: uuid`/`date-time`, a `pattern`) is checked by its type or pattern, not a made-up value. |
| Each documented response status of each operation (`400`, `401`, `404`, `409`, `422`, `5xx` …) | Refused / Headers and error body | At least one case that reaches it. A status the tester can't trigger in a deployed environment (a `500`, a `503`) → Blocked with what is needed (Environment, owner Engineering). |
| Each error code the contract names for an operation (in an `enum`, an example or the response description) | Refused | At least one case reaching it; its message from the contract's example, else from API §5. |
| Error response schema | Headers and error body | One case asserting the error body's exact shape and that no success fields come back. |
| Request schema constraints: each `required` field, `type`, `enum`, `pattern`/`format`, `minLength`/`maxLength`, `minimum`/`maximum`, `minItems`/`maxItems`, `additionalProperties: false` | Entry rule boundaries | One case per constraint: the field missing; the wrong type; a value outside the `enum`; one not matching the pattern; each limit at the edge (accepted) and one beyond (refused); an extra field. Expected status and code from the operation's responses. A violation the contract gives no status or code for → a Gap, not a case. |
| Parameters (`path`, `query`, `header`) with `required` and a schema | Entry rule boundaries | The same boundary cases as for body fields. |
| Response headers an operation declares | Headers and error body | One case per header and status it is declared on. |
| `security` (none, or a scheme) | Every group's Given / Refused | None → the Given sends no credentials. A scheme → one case with no credential and one with a wrong one, when the contract documents their status (`401`/`403`); the credential itself is an Environment need. |
| `servers` | Environment | A QA server URL, if listed; otherwise the base URL stays a need (API §2). |

**From the design and tasks** (always in the contract's shape):

| Source | Group | What it becomes |
|---|---|---|
| api-tasks B-task Unit test table — every row of an AC (the operation's task, e.g. B04) | Accepted / Refused | One case per row: the request body exactly as the row's Input; the expected status, response fields or error code from the row. |
| api-tasks B-task Unit test — boundary rows (validator, classifier tasks) | Entry rule boundaries | One case per row that can be sent over HTTP. Several inputs with the same expected result may share one case, listed in the row. |
| API §3 Request Body Schema — each numbered rule or constraint | Entry rule boundaries | Already covered by the rows above? Nothing more. A rule no row tests → one case built from the design's own example values. A rule with no example value → a Gap, not a case. |
| API §3 Headers — each header | Headers and error body | A case for each stated behaviour (e.g. a correlation ID echoed; generated when absent). |
| API §1 Authentication "None" | Every group's Given | The Given says requests carry no `Authorization` header; every accepted case then proves it. No separate case. A named role → one case per role allowed and refused, with its code. |
| A request the design gives no answer for (e.g. missing `Content-Type`, a malformed body) | — | No case. A Gap for `architect-unit-design`. |
| API §4 Response Body Schema | Every accepted case | Cross-checked with the contract's response schema; the expected fields come from the contract (above). A difference is a Gap. Without a contract: the expected fields and no others. |
| API §5 Standard Error Response Format | Headers and error body | Cross-checked with the contract's error schema, which the shape case uses (above). Without a contract: one case asserting the full error body shape (e.g. `code`, `message`, `field`, `correlationId`, `timestamp`) and that no result is returned. Every refused case also checks code, message and field. |
| API §5 each error code | Refused | Reached by at least one case; listed in Traceability. |
| API §8 Log Points, Mandatory Fields, Must NOT Be Logged | Logs | One case per log point the tester can see in the deployed logs, plus one case per "Must NOT be logged" item. Needs log access: list it in Environment; if there is none, the cases go to Blocked. |
| API §7 Service Levels with a figure | Performance | One case per figure, with the figure as the expected result. "–" → nothing. |
| api-tasks Not needed for this unit | — | No case. |
| api-tasks B-task Unit tests of internal structure (types serialise, a class's output) | — | No case. Listed under Not tested by QA. |
| API §2 Base URLs | Environment | The base URL for the QA environment. "–" → Environment shows it as needed, owner the Architect; cases use `<base-url>`. |
| API §12 Test Access | Environment | Each way to test as given: base URL, how to get access (non-prod client ID by reference, never a secret), test data. Fills what §2 leaves "–". |

## 4 · Source map: ui-design.md + ui-tasks.md → UI test cases

Each UI case is steps a person does in a browser on the deployed app, and exactly what they then see.

| Source | Group | What it becomes |
|---|---|---|
| ui-tasks E01 fixtures | Each group's Given | The starting state, word for word. |
| ui-tasks E-task tables — every row (AC-01, AC-02, AC-03 …) | Accepted / Refused / Clear | One case per row: the entry and action as the row says; the text shown, quoted exactly. |
| ui-tasks E-task scenario rows (keyboard, announced, …) | Keyboard and accessibility | One case per row. |
| UI §5 each state row (Loading, Empty, Error, Success, Offline / Timeout) | Screen states | One case per state that is not N/A, with how to trigger it in a deployed environment (e.g. stop or block the API for Offline). A state with no way to trigger it → Environment need. |
| UI §5 Edge Cases — each row | Edge cases | One case per row. |
| ui-tasks F-task Build bullets the user can see but no E row tests (double press, Clear during loading, edit after a result, entry sent unchanged) | Edge cases | One case each, expected result quoted from the bullet. |
| UI §6 each breakpoint | Responsive | One case per breakpoint, at a width inside it, with the layout as stated. |
| UI §7 each ticked item | Keyboard and accessibility | One case per item not already covered by an E row. An unticked item → Blocked, with the open question that holds it. |
| UI §8 UI Handling on Failure — each code and "no response" | Refused / Screen states | Covered by the rows above; listed in Traceability. |
| UI §10 Open Questions | Blocked | Each case it holds, with the question and owner. |
| ui-tasks F-task Unit tests of internal structure | — | No case. Listed under Not tested by QA. |

**Browsers and devices.** Only those the design or the project stack names. None named → Environment shows it as
needed (owner: Product Owner) and the UI cases say "the agreed browsers".

## 5 · How to write a case

| Column | Rule |
|---|---|
| ID | TA01… / TU01…, in the order of the groups. |
| Title | What it proves, in a few words (e.g. "Negative odd number is classified"). |
| Input / Steps | API: the request body and any header that matters, exactly. UI: numbered actions, each one thing the tester does. |
| Expected | Exact: status, fields and values, the code; on screen, the text in quotes, where it shows, what stays and what goes. Never "an error is shown". |
| Covers | The AC row, FR, BR, error code, decision or state it proves. At least one. |
| Source | Where the expected result comes from: the contract part, task and design section (e.g. `OAS POST /odd-even-checks 200 · B04 · API §4`). |
| Result | `Not run` in the draft. The tester fills Pass / Fail / Blocked with evidence and any defect link. |

- Every case's group has one **Given** line (the shared starting state); a case adds to it only when it differs.
- Each case tests one thing. Rows of the same rule with the same expected result may share a case.
- Expected text is quoted from the design or tasks, never paraphrased. Error messages are cited by code and live
  in the Error codes table.
- A case needs nothing outside its row, its group's Given, Environment and Error codes.
- No case for anything in Scope Out or Not needed for this unit.

## 6 · Summary, Environment, Blocked, Gaps, Not tested by QA, Traceability

- **Summary.** One sentence on the unit; counts of API and UI cases; how many blocked; gaps found.
- **Environment.** Everything a tester needs that the inputs don't give: base URLs, browsers, log access, how to
  make the API unavailable, test data. Each with its owner. Facts the inputs do give are written, with source.
- **Blocked.** Each blocked case with what it waits on and the owner.
- **Gaps.** Each design statement with no stated expected result, or any disagreement between `openapi.yaml`, design and tasks (and requirements, where §1 opened it), with the skill that fixes it. Never a case.
- **Not tested by QA.** The internal unit-test items and why (Engineering's unit tests cover them).
- **Traceability.** One row per FR, AC (with its row count), BR, error code, contract operation and documented
  response status, UI state, breakpoint and ticked accessibility item: the API cases, the UI cases. A row with
  neither is a hole.

## 7 · Checks before showing the draft (not written into the document)

1. The sections match the Type (§0).
2. Every AC row is a case on every surface the unit has (API and UI for `API + UI`).
3. Every error code is reached by an API case and, where there is a UI, shown by a UI case.
3a. Every `openapi.yaml` operation, documented response status, error code and request-schema constraint has a
    case or a Blocked row; every request and expected body uses the contract's names and shape.
4. Every BR appears in at least one case's Covers.
5. Every UI §5 state that isn't N/A, every §5 edge case, every §6 breakpoint and every ticked §7 item has a case.
6. Every log point and Must NOT be logged item has a case, or is in Blocked.
7. Every expected result traces to `openapi.yaml`, a design file or a task file; requirements.md opened only for a §1 reason, named in Built from; no invented value, URL, browser or account; messages exact.
8. No case tests Scope Out, a Not needed item or internal structure.
9. Every blocked case is in Blocked with its owner; every gap names the skill that fixes it.
10. Traceability has no empty row.
