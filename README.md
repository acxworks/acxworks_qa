# acxworks_qa

Claude skills that take a Jira epic through to executed API tests, in four steps:

```
Jira epic
   │
   ▼
qa_test_scenarios   →  every test scenario in the epic
   │  one scenario at a time
   ▼
qa_test_cases       →  the test cases for that scenario
   │  one scenario's test cases
   ▼
qa_test_data        →  a script that generates the test data, and the data it produces
   │                   (knowledge: test data + API request/response payloads)
   ▼
qa_test_execution   →  runs the cases through the Postman MCP in VS Code, and reports results
```

**Using this file with Claude:** give Claude this README and the reference skill (below), then name the one skill you
want to work on.

## Status

| Folder in `src/.claude/skills/` | What it is | State |
|---|---|---|
| `qa_test_scenarios` | Step 1 | `SKILL.md` is empty, to be written |
| `qa_test_cases` | Step 2 | `SKILL.md` is empty, to be written |
| `qa_test_data` | Step 3 | `SKILL.md` is empty, to be written |
| `qa_test_execution` | Step 4 | `SKILL.md` is empty, to be written |
| `qa-unit-test-cases` | **Reference only.** Shows how we want skills written | Complete; does not go to production |

`qa_test_cases` and `qa-unit-test-cases` have similar names but are different skills. The first is ours to build; the
second is the example to learn from.

## The four skills

### 1. `qa_test_scenarios`

- **Input:** a Jira epic.
- **Output:** all the test scenarios for the epic.
- **What a scenario is:** a thing the user or system does, not a specific check. Example: *logging in*.
- **Must hold:** not a single scenario is missed. Every requirement in the epic should trace to at least one scenario,
  so that a gap is visible.

### 2. `qa_test_cases`

- **Input:** one scenario from step 1.
- **Output:** the test cases for that scenario.
- **What a case is:** one specific check. Examples for *logging in*:
  - the username is too short
  - the password is too short
  - the password has no number
  - the password has no letter
  - the password has no special character
- **Must hold:** covers valid, invalid and boundary inputs, not only the happy path.

### 3. `qa_test_data`

- **Input:** the test cases of one scenario.
- **Knowledge provided to it:** the test data, and the API request and response payloads.
- **Output:** a test data generation script, and the test data it produces.
- **Must hold:**
  - **The data comes from a script.** Claude writes the script and the script generates the data; Claude does not write
    the values by hand. This is what makes the data deterministic: the same script and inputs give the same data. If
    the script uses random values, fix the seed.
  - **Every field gets data type checks.** Send the wrong type for each field in the payload, such as a string where an
    integer is expected.
  - **Every test case has data,** and each data row names the test case it belongs to.

### 4. `qa_test_execution`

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

It also points to `.claude/personas/qa-persona.md`, which is **not in this repo**.

## Still to decide

Ask the team before building on any of these. Claude should ask too, rather than assume.

| Question | Affects |
|---|---|
| How is the epic read: a Jira connection, or pasted or exported text? Are its child stories included? | Step 1 |
| How does each skill's output reach the next: saved files (where, what format) or the conversation? | All |
| What ID format links scenario → test case → test data → result? | All |
| Where does the shared QA persona file live, and who writes it? | All |
| Where are the test data and the request/response payloads kept, and in what format? | Step 3 |
| What language is the data generation script in, and what format does it output? | Step 3 |
| Which environment do tests run against, and how are credentials supplied? (Never commit them.) | Step 4 |
| Execution is through Postman, so it covers APIs. Are UI-only test cases in scope? | Steps 2 and 4 |

## Working on a skill

1. Read this file, then the reference `SKILL.md` and its knowledge, template and schemas.
2. Work on one skill at a time, in pipeline order. Each one's output is the next one's input.
3. Settle the open questions for that skill, and update the table above.
4. Write the skill, then try it on a real example and check nothing was missed.
5. Commit to a feature branch, not directly to `main`.

A prompt to start with:

> Read `README.md` and the reference skill in `src/.claude/skills/qa-unit-test-cases/`. I want to write
> `qa_test_scenarios`. Follow the reference's structure, not its content. Ask me about anything listed under "Still to
> decide" that affects this skill before you write it.
