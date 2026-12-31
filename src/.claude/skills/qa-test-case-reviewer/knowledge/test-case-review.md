# Knowledge: Reviewing test scenarios and test cases for gaps

The review answers three questions:

1. **Is any scenario missing?** Requirements → scenarios.
2. **Is anything in a scenario untested?** Scenarios → test cases.
3. **Would each test case catch the fault it is there for?** The quality of each case.

A scenarios review answers the first question, and whether each scenario is correct. A test cases review answers all three,
the first only when the requirements are supplied.

**Two readers.** The approver reads the verdict and the scenario table and knows whether the document can be approved. The
author reads the findings and knows exactly what to add or change.

## 1 · Inputs

| Input | Scenarios review | Test cases review | Used for |
|---|---|---|---|
| Requirements: epic, stories, acceptance criteria, recorded answers | Needed | Ask for them | Whether a scenario is missing, and the exact rule, limit or message |
| Scenarios | Needed: reviewed | Needed: a source | What must be tested: each scenario, its paths, rules, starting state and outcome |
| Test cases | Not used | Needed: reviewed | What is tested. There may be one document per scenario; read them all |
| Payloads or API contract | No | If supplied | Field names, types and limits |

- **An answer from the user, recorded in the scenarios document with its date,** counts as a requirement. The review says
  which requirements rest on such an answer.
- **Any layout works.** Find the scenarios, paths, cases, inputs and expected results by meaning, not by heading. Use the
  documents' own IDs. Where there are none, number the items in order and say so in the review.
- **Drafts can be reviewed.** Record each document's status in the header.
- **Requirements quoted inside the scenarios document** give exact words, but they don't show that the list is complete.
  Only the original requirements do.
- **Conflicts.** If requirements and scenarios disagree, that is a finding. Judge the cases by the requirements.
- **Scope.** All scenarios, unless the user names some. A scenario out of scope is listed as not reviewed.

## 2 · What must be tested

### 2.1 · Requirements → scenarios

Go through the requirements line by line, not through the scenarios document's own list. For every action, rule, limit,
role, state change, automatic behaviour, outside system, failure and quality figure, find the scenario and path that
covers it. Not found → a `Missing scenario` finding, or `Missing path` if a scenario exists for it. Skip only
what is out of scope:

- the requirements leave it out; or
- the scenarios document lists it under Out of scope with a reason, such as being covered in another epic, and a source.
  Its status is `Excluded`. A row with no reason or no source doesn't count.

**In a scenarios review** each of these is an expected check, with an ID. Then ask the 2.2 questions of each one: a "yes" that
the requirements state or clearly imply needs a row in a scenario. A row whose expected result isn't stated in the
requirements is right as it is when the question is listed under Gaps; its status is `Open`.

**In a test cases review,** continue with what was found. A missing scenario or path usually has no test case either: that is one finding,
not two. A missing path still gets an expected check in 2.2, which points to the same finding.

### 2.2 · Scenarios → expected checks

Start with one expected check for every path a scenario lists. The area names below are for finding checks; they aren't
written in the review. Then ask the questions below of every input, rule and
step. Each "yes" that the sources state or clearly imply is another expected check.

| Area | Ask |
|---|---|
| **Accepted** | Is each valid way to succeed tested? Each allowed value or variant? Optional input present and absent? Everything the outcome promises? |
| **Refused** | Each required input missing or empty? Wrong type or format? A value that isn't allowed? Each rule broken on its own? |
| **Boundary** | For each stated limit: just inside, exactly on it, just outside? At both ends? |
| **Permission** | Not signed in? Signed in with the wrong role? Someone else's data? |
| **State** | Record not found, already exists, or in the wrong state? The state afterwards confirmed? Nothing changed after a refusal? Repeated, or done twice at once? |
| **Failure** | Each outside system down, slow or returning an error? What the caller sees, and what is left behind? |
| **Quality** | Each stated figure, such as a response time or a rate limit? |
| **Across scenarios** | Does one scenario's outcome start another, so that the join needs a test? |

- **One check, one condition.** "Password rules" with four rules is four checks. Each end of a limit is one check: its
  values inside, on and outside the limit belong together. "8 to 64 characters" is two checks.
- **Name the source of every check:** a path, a requirement, or "implied by" one of them.
- **An area with no check** gets a reason, such as "no limits stated".
- **The sources don't give the result** → keep the check. It needs a case or an open question.

## 3 · Matching cases to checks

In a scenarios review, read "case" as "scenario row": it covers a check if it names the condition and gives the expected
result that the requirements state.

A case covers a check only if its **input** triggers the condition and its **expected result** would fail if the
behaviour were wrong. Judge by those two, not by the title or by what the case says it covers.

| Status | When |
|---|---|
| **Covered** | At least one case proves the check |
| **Partly** | Cases reach the condition but don't fully prove it: only one value at a limit, one of three roles, no state afterwards, or an expected result that is vague, wrong or unsourced |
| **Missing** | No case reaches it |
| **Open** | A case or a recorded question exists, but the expected result waits for an answer |
| **Excluded** | The documents leave it out on purpose and give a reason, such as "UI, tested elsewhere". Without a reason it is Missing |

A scenario's status is the worst status among its checks, in this order: Missing, Partly, Open, Excluded, Covered.
A scenario with no test cases at all is Missing, unless it is excluded on purpose with a reason.

**In the other direction,** each case must belong to a scenario in the document and match what that scenario does. A case
that fits another scenario is `Misplaced`. A case that no source supports is `Unsupported`.

## 4 · Quality of each scenario or case

**Each scenario**

| Question | Finding if not |
|---|---|
| Are its actor, starting state, rules and outcome what the requirements say? | `Mismatch` |
| Are the requirements it quotes word for word? | `Mismatch` |
| Does a source give every rule, role, number and message in it? | `Unsupported` |
| Is each expected result stated plainly, or marked as not stated and listed under Gaps? | `Vague result`, or `Unrecorded question` |
| If it says where each path is tested (API or screen), does that fit the path's expected result? | `Mismatch` |
| Is it something done by a user or the system, and not only one value of another scenario? | `Misplaced` |
| Is it different from every other scenario? | `Duplicate` |
| Are its IDs unique, and do its references exist? | `Broken reference` |
| Does its risk fit the harm a failure would do? | `Wrong priority` |

**Each test case**

| Question | Finding if not |
|---|---|
| Does it agree with its scenario: the same actor, starting state, rule and outcome? | `Mismatch` |
| Is every status, message, limit and value it expects given in a source, or marked as an assumption or question? | `Unsupported` |
| Is the expected result exact? "Works correctly", "as expected" and "an error is shown" are not | `Vague result` |
| Can someone run it from what is written: starting state, input, action? | `Not runnable` |
| Does it test one condition, so that a failure points to one cause? | `Combined conditions` |
| Is it different from every other case in input or expected result? | `Duplicate` |
| Is its ID unique, and do its references exist? | `Broken reference` |
| Does its priority fit the risk stated for the scenario? | `Wrong priority` |

Cases that share one expected result may be combined in one row if the row lists every input. Input described by class
("one character under the minimum") is enough; literal values aren't required.

## 5 · Findings

One finding per cause. If the same fault is in several cases, write one finding that lists them all.

| Field | Rule |
|---|---|
| ID | `F01`…, most severe first |
| Severity | See below |
| Type | `Missing scenario` · `Missing path` · `Missing test` · `Partly tested` · `Conflict` · `Unrecorded question` · a type from §3 or §4 |
| Where | The scenario, path and case IDs |
| What is wrong | With the source's words quoted |
| What to add or change | The condition to test and where its expected result comes from; if no source gives it, the question to ask and who can answer. Never a finished test case |

| Severity | When |
|---|---|
| **High** | A scenario, a listed path or a stated rule is Missing. Or a case would pass although the behaviour is wrong. Or a scenario or case contradicts its source. Or an implied check is Missing, and a fault there would lose or expose money or data, let someone in who shouldn't be, break compliance, or stop the user's main task for valid input |
| **Medium** | A check is Partly covered, any other implied check is Missing, a case can't be run or judged as written, a scenario or case is Unsupported or Misplaced, or a question that changes an expected result isn't recorded |
| **Low** | It doesn't affect what gets tested: duplicates, priority, references |

If two rows fit, use the higher one. Name the harm in every High finding for an implied check; belonging to an important
feature isn't enough. Open and Excluded checks aren't findings; they go in **Still untested**, with who can
resolve them. A question that nobody recorded is an `Unrecorded question` finding. If the check has no case either, write
one `Missing test` finding that includes the question.

## 6 · Verdict and approval

| Verdict | When |
|---|---|
| **Complete** | Every check in scope is Covered, there are no High or Medium findings, and the scenarios were checked against the requirements |
| **Complete with gaps** | No High findings, but there are Medium ones, or Open or Excluded checks, or the requirements weren't supplied |
| **Not complete** | At least one High finding |

The verdict is about the reviewed document, not about the product or its release. A person decides whether a gap is
accepted.
"No gap" always means no gap against the sources that were read; list those sources in the header.

**Can the document be approved?**

| Verdict | Approval |
|---|---|
| **Not complete** | No. A reason doesn't clear a High finding: the author fixes it, and the document is reviewed again |
| **Complete with gaps** | Yes, when the approver gives a reason for every Medium finding and every row in Still untested |
| **Complete** | Yes, no reason needed |

- One reason may cover several gaps. "Covered in another epic" is a good reason; record that epic's key.
- "Accepted" or "fine" alone isn't a reason. Ask what makes the gap acceptable.
- A reason accepts a gap; it doesn't answer it. An unknown expected result stays unknown.
- Low findings are shown but need no reason.
- A review of several test case documents → one decision for each document, using the findings on its scenario.
- Approval is for the document as it was reviewed. A later change needs a new review.

## 7 · Reviewing again

Look for an earlier review of the same document (storage §4). If there is one, read it only after step 8 of the flow, so that the new
review is made afresh. Then:

- Keep the ID of every finding that is still there. New findings take the next free number, whatever their severity.
- List each earlier finding that is gone under Resolved, with the case or change that resolved it.
- A gap the approver has accepted stays under Still untested, with the approver's handle and the reason. It no longer
  counts as a finding, and needs no new reason. A High finding can't be accepted.
- Add a row to the Change log.

## 8 · Checks before showing the review

1. Every scenario in the document is in the scenario table, or listed as not reviewed.
2. Every path of every scenario in scope has at least one row in Coverage, and every row has a status.
3. Every test case ID read, or every scenario row in a scenarios review, is in Coverage or in a finding. The number read matches the number in the documents.
4. Every `Covered` names its cases. Reopen those cases and confirm that the input and the expected result prove it.
5. Every `Missing` was searched for in all the test cases, including those of other scenarios.
6. Every Missing or Partly row has a finding, and every Open or Excluded row is in Still untested.
7. Every finding cites its source and says what to change. None asks for behaviour the sources don't support.
8. The counts add up, and the verdict follows §6.
9. No personal pronoun appears outside an exact quote, and no requirement is shown as an ID alone.
10. If the requirements weren't supplied, the header and the verdict say that scenario completeness wasn't checked.
