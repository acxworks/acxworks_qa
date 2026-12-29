# acxworks_qa

Claude skills that take a Jira epic through to executed API tests, in four steps:

```
Jira epic
   │
   ▼
qa-test-scenarios   →  every test scenario in the epic
   │  one scenario at a time
   ▼
qa-test-cases       →  the test cases for that scenario
   │  one scenario's test cases
   ▼
qa-test-data        →  a script that generates the test data, and the data it produces
   │                   (knowledge: test data + API request/response payloads)
   ▼
qa-test-execution   →  runs the cases through the Postman MCP in VS Code, and reports results
```

**Using this file with Claude:** give Claude this README and the reference skill (below), then name the one skill you
want to work on.

## Status

| Folder in `src/.claude/skills/` | What it is | State |
|---|---|---|
| `qa-test-scenarios` | Step 1 | Written; not yet tried on a real epic |
| `qa-test-cases` | Step 2 | Written; not yet tried on a real scenario |
| `qa-test-data` | Step 3 | Written; not yet tried on real test cases |
| `qa-test-execution` | Step 4 | `SKILL.md` is empty, to be written |
| `qa-unit-test-cases` | **Reference only.** Shows how we want skills written | Complete; does not go to production |

`qa-test-cases` and `qa-unit-test-cases` have similar names but are different skills. The first is ours to build; the
second is the example to learn from.

## The four skills

### 1. `qa-test-scenarios`

- **Input:** a Jira epic and its child stories, read from Jira. Pasted text or a file works when Jira isn't connected.
- **Output:** all the test scenarios for the epic, saved as a QA story under the epic once the user agrees, with Status `Draft`.
- **What a scenario is:** a thing the user or system does, not a specific check. Example: *logging in*.
- **Must hold:** not a single scenario is missed. Every requirement in the epic should trace to at least one scenario,
  so that a gap is visible.

### 2. `qa-test-cases`

- **Input:** one scenario from step 1.
- **Output:** the test cases for that scenario.
- **What a case is:** one specific check. Examples for *logging in*:
  - the username is too short
  - the password is too short
  - the password has no number
  - the password has no letter
  - the password has no special character
- **Must hold:** covers valid, invalid and boundary inputs, not only the happy path.

### 3. `qa-test-data`

- **Input:** the test cases document, as a file or pasted text. Its Status must be `Approved`; otherwise the skill stops.
- **Knowledge provided to it:** the test data, and the API request and response payloads.
- **Output:** a Postman collection (JSON) with all the test data, ready to import and run.
- **Must hold:**
  - **The data comes from a script.** The script is part of the skill. Claude describes what each test case needs in a
    data spec, and the script generates the values; Claude does not write them by hand. This is what makes the data
    deterministic: the same data spec gives the same collection.
  - **Every field gets data type checks.** Send the wrong type for each field in the payload, such as a string where an
    integer is expected.
  - **Every test case has data,** and each data row names the test case it belongs to.

### 4. `qa-test-execution`

- **Input:** the test cases from step 2 and the test data from step 3.
- **Tool:** the Postman MCP, connected in VS Code.
- **Output:** the result of each test case.
- **Must hold:** results are what Postman actually returned. A case that could not be run is reported as not run, never
  as passed.

## How we write a skill

Learn the structure from `src/.claude/skills/qa-unit-test-cases/`. The main idea is that **`SKILL.md` stays lean:
persona and knowledge are injected by reference, and guardrails stay in the skill.**

| Part | Where it lives | What it holds |
|---|---|---|
| Persona | Outside the skill, in a shared file; the skill references it and states only its overrides | Who Claude is acting as and how it thinks |
| Knowledge | `knowledge/*.md`, referenced from the skill | The domain detail: how to do the work, source maps, writing rules, checks |
| Templates | `templates/*.md`, referenced | The exact shape of the document produced |
| Schemas | `schemas/input.schema.json`, `schemas/output.schema.json`, referenced | What the skill accepts and returns |
| **Guardrails** | **Inside `SKILL.md`** | The rules that must never be broken |
| **Execution flow** | **Inside `SKILL.md`** | The numbered steps, pointing to the knowledge for detail |

`SKILL.md` follows this order:

1. Frontmatter: `name`, `description`, and `metadata` naming the persona, schemas, templates and knowledge
2. Input and Output: references to the files above
3. A · Persona and Cognitive: a reference, plus overrides
4. B · Knowledge: a reference, plus a short summary
5. C · Guardrails: written in full
6. D · Execution flow: numbered steps, including checking the draft and getting the user's approval

Habits in the reference worth keeping:

- **Every expected result has a source.** Nothing is invented; what the inputs don't say is reported as a gap.
- **Coverage is checked, not assumed.** List what must be covered first, write, then check against that list.
- **Expected results are exact.** Never "an error is shown".
- **Stable IDs** link each item back to what it came from.

### Take the structure from the reference, not its content

The reference belongs to a different workflow. These parts do not apply here unless we decide they do:

- Its inputs: units, `openapi.yaml`, design files and task files. Ours starts from a Jira epic.
- Its System of Record (SoR) tools, such as `workitem_get` and `artifact_get`.
- Its "nothing is saved" rule.
- Its links to other skills, such as `architect-unit-tasks`.

The persona it points to is in this repo, at `src/.claude/persona/qa-engineer.md`. The review skill uses `qa-lead.md`, in
the same folder.

## Still to decide

Ask the team before building on any of these. Claude should ask too, rather than assume.

| Question | Affects |
|---|---|
| Which environment do tests run against, and how are credentials supplied? (Never commit them.) | Step 4 |

## Decided

| Decision | Affects |
|---|---|
| The epic is read from Jira with its child stories. Pasted text or a file is the fallback. | Step 1 |
| Scenarios are saved as a story under the epic, labelled `qa-test-scenarios`. | Steps 1 and 2 |
| IDs are short: `TS01` scenario, `TS01-TC01` test case, `TS01-TC01-D01` test data. | All |
| The persona is `src/.claude/persona/qa-engineer.md` for every skill except the review skill. | Steps 1 to 4 |
| The review skill (`qa-test-case-reviewer`) uses the persona `src/.claude/persona/qa-lead.md`. | Review |
| The review skill (`qa-test-case-reviewer`) reviews both the scenarios and the test cases. Only it sets Status to `Approved` and fills in Approved by. | All |
| `qa-test-cases` runs only on scenarios with Status `Approved`. | Step 2 |
| `qa-test-data` runs only on a test cases document with Status `Approved`. | Step 3 |
| Scenarios cover API and UI. `qa-test-cases` writes cases only for API paths and lists UI paths as not covered. | Steps 2 to 4 |
| `qa-test-cases` is invoked as `<EPIC-KEY> <scenario>`, where the scenario is its title or TS ID. | Step 2 |

## Working on a skill

1. Read this file, then the reference `SKILL.md` and its knowledge, template and schemas.
2. Work on one skill at a time, in pipeline order. Each one's output is the next one's input.
3. Settle the open questions for that skill, and update the table above.
4. Write the skill, then try it on a real example and check nothing was missed.
5. Commit to a feature branch, not directly to `main`.

A prompt to start with:

> Read `README.md` and the reference skill in `src/.claude/skills/qa-unit-test-cases/`. I want to write
> `qa-test-scenarios`. Follow the reference's structure, not its content. Ask me about anything listed under "Still to
> decide" that affects this skill before you write it.
