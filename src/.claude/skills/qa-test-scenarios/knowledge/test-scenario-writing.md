# Knowledge: Writing QA test scenarios for one epic

How to turn a Jira epic and its child stories into the full list of test scenarios. `qa-test-cases` then takes one
scenario at a time and writes the specific checks for it.

**Two readers.** A QA lead reads the Summary, Gaps and Traceability and knows what is covered. `qa-test-cases` reads
one scenario and knows what to write cases for, and where each rule came from.

**Terms**
- **Requirement item (R01…):** one testable statement taken from the epic or a child story.
- **Scenario (TS01…):** one thing the user or the system does.
- **Path:** a way through a scenario that the test cases must cover, such as "refused: password rules not met".
- **QA story:** the Jira story, labelled `qa-test-scenarios`, that holds the approved scenarios.

## 1 · Inputs

| Input | Where it comes from | How it is used |
|---|---|---|
| Epic | Jira, by key: summary, description, acceptance criteria (including a custom field), status | Source of requirement items |
| Child stories | Jira: every issue whose parent is the epic (`parent = <EPIC-KEY>`; older projects use the Epic Link field). Read every page of results. | Source of requirement items, from the same fields |
| Comments on the epic and its stories | Jira | Never a source on their own. A comment that adds to or contradicts a requirement is a Gap until the user confirms it. |
| Sub-tasks, linked issues, attachments, linked pages | Jira | Listed in Built from as not read. If a requirement depends on one ("see attached rules"), ask the user for it. |
| Pasted text or an exported file | The user, when Jira can't be read | Replaces the Jira read. Built from says so. |
| Existing QA story | Jira: a child of the epic labelled `qa-test-scenarios` | Read only for its IDs and earlier content (§6). **Never a source of requirements.** |

**Left out, but listed in Built from with the reason:** the QA story, and child stories closed as cancelled, duplicate
or won't do. If a status is unclear, ask.

## 2 · Preconditions

| Check | If it fails |
|---|---|
| The epic was read in full, from Jira or from text the user supplied | `blocking`. Tell the user to connect Jira through `/mcp`, or to paste the epic. |
| The issue is an epic | Stop and ask. A single story can be used only if the user says so. |
| Every child story was read, and the number read matches the number found | `blocking`. Name the stories that couldn't be read. |
| The epic or its stories hold at least one testable statement | `blocking`. Return to the epic's owner. |
| Each child story has acceptance criteria | Not blocking. Use its description, and record a Gap. |

Report every failed check, not only the first.

## 3 · List the requirement items first

Go through the epic, then each child story, line by line. Give every testable statement an ID, its Jira key, and its
exact words. This list is what coverage is checked against, so finish it before writing any scenario.

| Look for | Example |
|---|---|
| An action by a user or another system | "A customer can log in with email and password" |
| A rule, limit or format | "The password needs 8 or more characters and a number" |
| A role or permission | "Only an admin can deactivate a user" |
| A state or a change of state | "The account locks after 5 failed attempts" |
| Something the system does by itself | "A reminder is sent after 24 hours" |
| An exchange with another system | "The payment is confirmed by the provider" |
| A failure and how it is handled | "If the provider is down, the order stays pending" |
| A quality figure | "The response takes less than 2 seconds" |

- Split a sentence that holds two statements into two items.
- The same statement in two places is one item with both sources. If the two differ, it is a Gap.
- A statement that can't be tested as written ("must be user friendly") is still listed, and becomes a Gap.
- A statement marked out of scope goes in Out of scope, with its source.

## 4 · From requirement items to scenarios

**A scenario is something done, not a check of one value.** Test: can you say it as "<who> <does what>"?

| Scenario | Not a scenario: a test case for step 2 |
|---|---|
| Customer logs in | The password is too short |
| Customer resets a forgotten password | The password has no number |
| System locks an account after repeated failures | The fifth attempt locks, the fourth does not |

**Start a new scenario when** the actor's goal, the trigger or the end state is different. Locking an account has its
own trigger and end state, so it is separate from logging in.

**Keep it in the same scenario when** only the input value changes. Record it as a path instead.

**Go through these questions for every requirement item.** Each "yes" is a scenario or a path:

1. Who else does this, and who must be refused?
2. What starts it: a person, another system, a schedule?
3. What has to exist first, and what happens when it doesn't?
4. How can it be refused or fail?
5. Can it be cancelled, repeated, or done by two people at once?
6. What does it change, and who or what is told about it?
7. What happens when a system it depends on is slow or down?
8. What can happen next: view, change, undo, expire?
9. Which stories work together, so that the journey across them needs its own scenario?

**When the epic doesn't answer a question:**
- The epic states the behaviour → write the scenario or path.
- The epic implies it but doesn't state the outcome → write the path marked `Outcome not stated`, and add a Gap.
- Nothing in the epic relates to it → write nothing. Never add a feature that nobody asked for.

## 5 · How to write a scenario

| Field | Rule |
|---|---|
| ID | TS01…, in the order a user would meet them. Never renumbered (§6). |
| Title | "<Who> <does what>", in a few words. |
| Actor | The role or system, named as the epic names it. |
| Surface | `API`, `UI`, `API + UI`, or `Not stated`. Only what the epic says. |
| Risk | `High` when a failure affects money, data, security, compliance or the user's main task; `Medium` when it blocks a secondary task; `Low` otherwise. Give the reason in a few words. This orders testing; it is not a business priority. |
| Starting state | What must be true before it starts. |
| Outcome | What is true when it succeeds, as the epic states it. |
| Covers | Every requirement item it proves (R01, R04). At least one. |
| Paths to cover | One row per path: its type, what happens, and its requirement item. |

**Path types:** `Accepted` · `Refused` · `Boundary` · `Permission` · `State` · `Failure` · `Quality`. Use only those the
scenario has. Every scenario has at least one `Accepted` path, unless it exists only to prove a refusal.

- A path says **what** must be covered ("Refused: password rules not met"). It never lists the test values;
  `qa-test-cases` does that.
- Quote rules, limits and messages exactly. Never fill in a number, message or status code the epic doesn't give.

## 6 · Running again on the same epic

The approved scenarios may already have test cases and data linked to their IDs, so IDs must stay the same.

- Match requirement items and scenarios to the earlier ones by meaning, and keep their IDs.
- New ones take the next free number. Never reuse a number.
- A scenario that no longer applies is struck through with the reason, not deleted.
- If someone edited the QA story by hand, keep their change or ask about it. Never overwrite it silently.
- Show what was added, changed and removed before asking for approval, and add a Change log row.

## 7 · Where the approved scenarios are saved

**Epic read from Jira → one QA story under the epic.**

| Field | Value |
|---|---|
| Type | Story. If the project has no Story type, ask which to use. |
| Parent | The epic |
| Title | `QA: Test scenarios for <EPIC-KEY>` |
| Label | `qa-test-scenarios` |
| Description | The approved document, filled in from the template |

- Look for the label under the epic first. One found → update it. None → create it. Several that aren't parts of one
  set → ask which to use.
- Jira descriptions hold about 32,000 characters. If the document is longer, split it between scenarios into a second
  story titled `… (part 2)` with the same label. Never shorten the content to make it fit.
- If the project requires other fields, ask the user for them. Never make up a value.
- Read the story back afterwards. Check that every TS and R ID is there and the tables are intact.

**Epic supplied as text → `qa-workspace/outputs/01-scenarios/<EPIC-KEY>-test-scenarios.md` in the repo.** With no key, ask for a short name to use. Save
to this file too when Jira refuses the write, and say so.

## 8 · Closing sections

- **Summary.** One sentence on the epic, then the counts: stories read, requirement items, scenarios, gaps.
- **Gaps.** Every statement that is missing, unclear or contradictory: the question, where it is, who can answer it
  (the epic's owner unless the epic names someone), and which scenarios it affects.
- **Assumptions.** Anything inferred, and what changes if it is wrong.
- **Out of scope.** What the epic excludes, with its source.
- **Traceability.** One row per requirement item: its source, its exact words, and the scenarios or Gap that cover it.

## 9 · Checks before showing the draft (not written into the document)

1. Every child story found is in Built from, as read or as left out with a reason.
2. Every testable statement in the epic and its stories is a requirement item. Re-read the source to check, not the list.
3. Every requirement item has a scenario, a Gap or an Out of scope row. Traceability has no empty row.
4. Every scenario covers at least one requirement item, and every path names one.
5. The §4 questions were asked of every requirement item.
6. Every role, state and outside system the epic names appears in at least one scenario.
7. No scenario is only a check of one value, and no two scenarios have the same goal, trigger and end state.
8. No number, message, code, role or behaviour is made up. Every `Outcome not stated` has a Gap.
9. On a second run, no ID changed or was reused.
