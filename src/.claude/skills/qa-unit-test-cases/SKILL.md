---
name: qa-unit-test-cases
description: QA – Test cases for one unit. Turns the unit's API contract (contracts/openapi.yaml), design files (api-design.md, ui-design.md) and approved task files (api-tasks.md, ui-tasks.md) into test-cases.md – API cases from the contract's operations, schemas, status codes, examples and error codes, with design and tasks adding AC rows, messages, logs and the screen (requirements.md opened only if a question stays open; nothing else read) – the cases a QA Engineer runs against a deployed environment, via the API and on screen. Every AC row is tested on every surface the unit has; every error code, UI state, edge case, breakpoint, accessibility item and log rule gets a case with an exact expected result traced to its source. Lists what the tester's environment needs, what is blocked, and any gap for the skill that owns it. Shows the cases in Claude Code from its template for approval; the approved version stays in the conversation for the run skills. Saves nothing: no file, repo or SoR.
metadata:
  persona: QA Engineer
  level: unit
  input: schemas/input.schema.json
  output: schemas/output.schema.json
  templates: templates/test-cases.md
  knowledge: knowledge/test-case-writing.md
---

# Skill: Test cases (QA)

One unit per run. Produces one `test-cases.md`, shown in Claude Code from the template: API cases, UI cases, or
both, as the unit's Type decides. Test cases
never repair the design or the tasks: a gap goes back to the skill that owns it.

## Input and Output
- **Input:** @.claude/skills/qa-unit-test-cases/schemas/input.schema.json — the unit id; optionally the QA
  local copies of the files, and the output JSON of `architect-unit-tasks`.
- **Where output goes:** @.claude/personas/qa-persona.md (Where your output goes) — shown in Claude Code; nothing saved
- **Output:** @.claude/skills/qa-unit-test-cases/schemas/output.schema.json
- **Template:** @.claude/skills/qa-unit-test-cases/templates/test-cases.md
- **Knowledge:** @.claude/skills/qa-unit-test-cases/knowledge/test-case-writing.md — sections, inputs,
  preconditions, the source maps, how to write a case, the closing sections and the checks

**Terms used below**
- **SoR (System of Record):** where units and their artifacts are stored, reached only through `workitem_get`,
  `tracker_get`, `artifact_list` and `artifact_get`. This skill only reads from it.
- **IDs:** FR-nn, AC-nn, BR-nn and `AC-nn/<Case>` rows as the task files cite them; task IDs B01…, F01…, E01…;
  test case IDs TA01… (API) and TU01… (UI).

## A · Persona and Cognitive
Use **A · Identity** and **B · Cognitive** in @.claude/personas/qa-persona.md, with these overrides:
- **The contract, the design and the tasks are the sources.** Every case, input and expected result comes from
  `openapi.yaml`, a design file or a task file, quoted exactly; at the API boundary the contract wins, and a
  disagreement is a gap. `requirements.md` is opened only when they leave a question open (knowledge §1), and never
  becomes the source of a case. No other file (intent.md, the code, an earlier run's cases) is read.
- **Deployed, not local.** Every case is run against a deployed environment, through the API or the screen. Never
  a case that needs the code, a test framework or a mock.

## B · Knowledge

### Working from the inputs
- Read `openapi.yaml` and every design and task file the Type needs in full. Never write cases from a summary.
- API cases are derived from `openapi.yaml`: every operation, documented status, error code, example and
  request-schema constraint (knowledge §3), with requests and expected bodies in the contract's names and shape.
  No contract (an older unit) → API §3–§5, said in Built from and returned as a gap.
- Never invent a base URL, browser, account, test value or expected result. What the inputs don't give goes in
  Environment (with its owner) or Gaps (with the skill that fixes it).

### Writing the file
Follow @.claude/skills/qa-unit-test-cases/knowledge/test-case-writing.md in full. In short: §0 decides the
sections; §1–§2 are the inputs and preconditions; §3–§4 map every contract, design and task part to a case; §5 is the case
shape; §6 the closing sections; §7 the checks before showing the draft.

## C · Guardrails
- **Sections follow the Type.** API cases only for `API` / `API + UI`; UI cases only for `UI` / `API + UI`.
- **Contract, design and tasks only.** Cases come from `openapi.yaml`, the design and the task files;
  `requirements.md` only for a reason in knowledge §1, recorded in Built from. Nothing else is read.
- **The contract's shape.** Every API request and expected body uses the contract's paths, methods and field
  names. Contract and design disagree → the case follows the contract and the difference is a gap; never pick
  the design's version quietly.
- **Design and tasks are inputs, not drafts.** Never change or reinterpret an AC row, rule, code, message or state.
- **Every expected result has a source.** Quoted exactly; messages cited by code from the Error codes table.
- **Nothing lost, nothing added.** Every AC row on every surface; every error code, BR, state, edge case,
  breakpoint, ticked accessibility item and log rule has a case or a Blocked row. No case for Scope Out, Not
  needed, or internal structure.
- **Deployed only.** No case needs the source code, a unit-test framework or a mock.
- **No invented environment.** Unknown URLs, browsers, accounts and access are listed as needed, with an owner.
- **Read-only on the SoR.** Never `artifact_put`, `activity_update` or `status_transition`.
- **Shown, not stored** (as the persona's Where your output goes says). Nothing is saved, approved or not.
- **Drafts until approved.** Never present the cases as approved before the user says so.
- **Links by name.** Write every link as a Markdown link named by its file or item, never a bare URL: `[intent.md](<url>)`, `[#12 Unit title](<issue url>)`, `[PR #34](<pr url>)`.

## D · Execution flow

1. **Load the instructions.**
   - Read the files in **Input and Output** and @.claude/personas/qa-persona.md if they aren't in your context.
     If one can't be read, stop and say which.

2. **Identify the unit.**
   - The user gives a unit id (e.g. `AXW-C001-U001`) or an alias; for an alias, find it with `unit_list`.
   - `workitem_get(<unit-id>)`: status `designed`, `ready` or `handed-off`; note capability and project.
   - `tracker_get(<unit-id>)`: `architect-unit-tasks` signalled `success` or `warning`. If not, stop: tasks must
     finish first.
   - If the SoR tools aren't available, use `local_inputs` from the input, or ask the user for the files, and
     say so in the header Built from row.

3. **Read the inputs** (knowledge §0–§1).
   - The Type comes from the task file header. Per the Type: `contracts/openapi.yaml`, `api-design.md`,
     `api-tasks.md`, `ui-design.md`, `ui-tasks.md`; for type `UI`, the providing unit's `openapi.yaml` and
     `api-design.md`.
   - If a design or task file the Type needs is missing, stop and say which. No `openapi.yaml` → go on from API
     §3–§5 and say so (knowledge §1).
   - Open `requirements.md` only for one of the reasons in knowledge §1, and record each reason in the header
     Built from row. Don't read `intent.md` or the code.
   - Files from a git folder (local copies): check for another version of the unit's design or tasks on other
     branches or open pull requests (`git log --all --oneline -- <unit folder>`, `gh pr list`), contract
     included. One found → show both versions side by side (field names, error codes, status, merged or not) and
     ask which to use; name the branch and commit of each file, contract included, in Built from.

4. **Check the preconditions** (knowledge §2).
   - Report **every** failed check, each with the skill that fixes it. Any failure is `blocking`: write nothing
     and go to step 10.

5. **List what must be covered** (knowledge §3–§4).
   - Every AC row (from the task tables), FR, BR and error code the design and task files name.
   - API: from `openapi.yaml`, every operation, documented response status, error code, request and response
     example, request-schema constraint, parameter, response header and security scheme; from the design, every
     header behaviour, the error body, each log point and Must NOT be logged item, each service-level figure.
   - UI: each state, edge case, breakpoint, ticked accessibility item, E-task scenario, and each visible F-task
     behaviour no E row tests.
   - Every open question in a design file and the tasks it blocks. This list is the checklist for step 8.

6. **Write the API test cases** (knowledge §3, §5) — for `API` and `API + UI`.
   - Groups in order: Accepted · Refused · Entry rule boundaries · Headers and error body · Logs · Performance
     (only those the unit has). One Given per group.

7. **Write the UI test cases** (knowledge §4, §5) — for `UI` and `API + UI`.
   - Groups in order: Accepted · Refused · Clear (or the unit's other actions) · Screen states · Edge cases ·
     Responsive · Keyboard and accessibility. One Given per group, from the E01 fixtures.

8. **Close the file and check it** (knowledge §6–§7).
   - Fill Environment, Error codes, Blocked, Gaps, Not tested by QA and Traceability.
   - Run every check in knowledge §7 against the step 5 list. A missing item: add the case if the design states
     its expected result; otherwise it is a gap for the owning skill.
   - Re-read as a tester who has never seen the code: can each case be run from its row alone?
   - Check the draft against every guardrail. Fix any break before showing it.

9. **Show the test cases and get the user's approval.**
   - Write the Summary last. Show the full draft in the conversation, filled in from the template, every section
     in order (never a summary in its place); then a few lines: case counts, what is blocked and why, environment
     needs, gaps.
   - Make the changes the user asks for and show it again.
   - Only on explicit approval: set Status to `Approved`, fill Approved by and the Change log, and show the approved
     version in full. That shown version is what `qa-unit-api-test` and `qa-unit-ui-test` run, in this
     conversation. Nothing is saved.

10. **Report back.** The test cases shown in step 9 are the answer. After them, at most a few plain lines: case
    counts, what is blocked and who owns it, the gaps returned, and what needs the user (approval or changes).
    The output schema is for a calling skill or agent: never print it as JSON in the conversation unless the user asks for it.

**Example.**
User: "Write test cases for AXW-C001-U001."
