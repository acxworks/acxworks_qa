# Storage: where documents are found and saved

The only instruction file that names storage folders. A skill says what it saves; this file says where, and how to ask.
Paths are relative to the folder that holds `.claude`.

## 1 · Default locations

**Saved documents**

| Document | Default location |
|---|---|
| Test scenarios | `qa-workspace/outputs/01-scenarios/<EPIC-KEY>-test-scenarios.md` |
| Test cases | `qa-workspace/outputs/02-test-cases/<EPIC-KEY>-<TS01>-test-cases.md` |
| Review | `qa-workspace/outputs/03-review/<file name of the reviewed document, without .md>-review.md` |
| API test data (a folder) | `qa-workspace/outputs/04-test-data/api/<name>/` |

- No epic key → ask for a short name to use in its place.
- Review of pasted text → `<EPIC-KEY>-scenarios-review.md` or `<EPIC-KEY>-<TS01>-test-cases-review.md`.

**Supplied inputs**

| Input | Default location |
|---|---|
| API workbook | `qa-workspace/inputs/cp-apis.xlsx` |
| Facts file for the API workbook | `qa-workspace/inputs/cp-apis-facts.json` |
| Epic or user story, when not read from Jira | `qa-workspace/inputs/` |
| API contract or sample payloads | `qa-workspace/inputs/` |

## 2 · Before saving

1. **Ask every time, before anything is written.** Name the document and the full default location, and offer another:
   "Save the test cases to `<default location>`? Reply yes, or give another location."
2. If something is already saved there, say so in the question, and say that it will be updated or replaced.
3. Wait for a clear answer. Agreeing to the content isn't agreeing to a location that hasn't been shown.
   - **Yes** → the default location.
   - **Another location** → that location. A folder without a file name → keep the default file name.
   - **No** → save nothing. The result stays in the conversation; say that it isn't saved.
4. One answer covers one document, or one folder of test data, in this run. Changing the same document again in the same
   run needs no new question about its location.

**Local files only for now.** If the user asks for Jira or another service, say that it isn't supported yet and offer a
local location. Create or change nothing in that service.

## 3 · After saving

Read the document back and compare it with what the user agreed to. Report the location that was really used. If the save
fails, say so with the error, and ask for another location; never choose one without asking.

## 4 · Finding a document or an input

Look in this order, and stop at the first that applies:

1. What the user gives: a path, a link or pasted text.
2. The default location in §1.
3. Not found → say where it was looked for, and ask for its location.

- More than one document could be meant → list them and ask.
- Looking for an earlier version of a document before writing it again: if there is none at the default location, go on
  as a first version, and say so when showing the draft, so that the user can point to one saved elsewhere.
