# Knowledge: Creating test data for API test cases

How to turn a test cases document into a data spec, which `scripts/generate_combinations.py` turns into a Postman collection. Claude decides which rule each test case needs. The script makes the values, so the same data spec always gives the same collection.

## 1 · Inputs

| Input | Where it comes from | Used for |
|---|---|---|
| Test cases document | A file or pasted text | Test case IDs, titles, conditions, expected results |
| API details | The API workbook, unless the user gives another source | Addresses, services, field names, data types, limits, responses, errors |

- The document's Status must be `Approved`. `Draft`, any other status, or no status → stop. This applies to pasted text
  too.
- Use the IDs exactly as the document writes them, whatever their format.
- The document can cover both API and UI. A case that is only about the screen gets a `not_run_reason`.
- The document and the API details disagree → ask which is right. Never choose quietly.
- **A sample payload shows a value, not a rule.** `"age": 30` suggests an integer, but not its limits or whether it is
  required. When only a sample is given, list the data types read from it and ask the user to confirm them.
- **Only the user can fill a hole in the inputs.** See Settling what isn't known, below.
- Real personal data in a sample is not copied. Leave the value out and let the script make one.

### Settling what isn't known

Before writing the data spec, go through every service the test cases use and check that the inputs state each of these:

| Fact | Ask when |
|---|---|
| Address, method, path | It is missing or unclear |
| Authentication | The kind, the header that carries a key, or the caller whose token is used isn't stated |
| Shape of the request | How the request names the service, or what goes around the data, isn't stated |
| Fields | A name, data type, limit, allowed value or format that a test case needs isn't stated, or is only shown by a sample |
| Expected result | A test case or data type check has none |
| Records | A test case needs a record, and it isn't clear which one to use or how to create it |

- One question for each unknown, with what it affects. The same unknown in many services or rows is one question.
- **A suggestion is allowed, going ahead with it isn't.** Write it so that a yes is clear: "The workbook doesn't say which
  header carries the function key. Azure Functions normally uses `x-functions-key`. Should it be used here?"
- **Only a clear answer settles a question.** "Look at the workbook" means: look again, and if it isn't there, say so and
  ask again. An answer to one question doesn't settle another.
- **Not answered → nothing is created.** Not a part of it, and not with a note that something was assumed.
- The user may decide to leave something open, such as an expected result that nobody knows yet. That is an answer.
  A fact the request can't be sent without can't be left open: leave out that service, if the user agrees.

### Reading the API workbook

The workbook has three sheets. `API Endpoints` lists the address of each app. The other two, `cp-infra` and
`cp-services`, describe the services of one app each. Read all three.

| Where | Gives |
|---|---|
| API Endpoints: Base path | `api_url` (up to the host name) and `base_path` (the rest, or `""` when there is no more) |
| API Endpoints: Endpoint | `method` and `path` |
| API Endpoints: API | The kind of authentication |
| Service | `service`, and the request `id` as `<app>.<service>` |
| Called by | Who may call it, so which token the valid request needs, and which callers a permission case uses |
| Request (JSON) | The fields and a sample, quoted in `samples`. Notes and What it does can name more optional fields. |
| Response, Errors, Notes | Expected results, limits, allowed values, naming rules |
| Status | `service_status`. Quote it. |

- **The same service name can be in both apps** with a different payload. Always take the row from the right sheet.
- **A service can have two addresses:** signed in, and public. Describe each one the test cases use as its own request,
  the second with the ID `<app>.<service>.public`.
- **Authentication:** signed in → `bearer`; public → `none`; function key → `api_key`. The workbook
  doesn't say how the key is sent (which header, or in the address): ask.
- **All services share one endpoint,** and the request names the service. The workbook doesn't show this; the user stated
  it: `{"service": "check_email_available", "payload": {"email": "..."}}`. Put it in `envelope` (§2). The Request column
  holds only the `payload` part.
- **A shortened value,** such as `9b1c4e2a-...`, isn't a valid sample. Use the full value if the workbook has it
  elsewhere; otherwise a variable.
- **IDs in a sample** (tenant, workspace, user, group) may not exist in the environment under test. Where the record must
  exist, use a variable, or create the record first and save its ID.
- **Not implemented or partial:** the row's Notes say what the service does today. If the test case expects something
  else, report the difference; don't change the expected result.
- An empty Errors cell means that no error is stated, not that there is none.

## 2 · The data spec

`templates/input-format.json` is a complete example.

**Top level**

| Key | Meaning |
|---|---|
| `name` | Name of the test data |
| `source` | The test cases document it came from |
| `document_case_ids` | Every test case ID in the document. The script stops if one has no entry in `cases`. |
| `variables` | §6 |
| `requests` | Each service, described once. Each one becomes a folder in Postman. |
| `cases` | Every test case, in the order they must run |

**Request**

| Key | Meaning |
|---|---|
| `id` | `<app>.<service>` |
| `api_url`, `base_path`, `method`, `path` | The address, in four parts. A value in the path is written `/users/{id}`. |
| `auth` | Below |
| `fields` | Below. `[]` when the service takes no data. |
| `samples` | Sample requests quoted from the inputs, kept for reference |
| `service`, `service_status` | The service's name and status, when the API has named services |
| `envelope` | What the API expects around the data, with `"$payload"` where the data goes: `{"service": "store_user", "payload": "$payload"}`. Only as the inputs or the user state it. |
| `response_schema` | JSON Schema of the response data when the request is accepted, from the Response column. Only the types and fields it shows. Without one, the AJV check of the response is skipped. |
| `error_schema` | `{"statuses": [400], "schema": {...}}`: JSON Schema of the whole reply for the error codes the inputs describe |
| `headers` | Fixed headers |
| `type_case`, `type_expected` | §4 |

**Field**

| Key | Meaning |
|---|---|
| `path` | Name; nested fields as `address.city` or `items[0].qty`. List the parent object or array as its own field too. |
| `in` | `body` (default), `query`, `path` or `header` |
| `type` | `string`, `integer`, `number`, `boolean`, `array`, `object` |
| `required` | `true` only when the inputs say so |
| `nullable` | `true` or `false`, only when the inputs say so |
| `min_length`, `max_length`, `minimum`, `maximum`, `enum`, `pattern`, `format` | Limits, as the inputs give them. Formats the script can make: `email`, `uuid`, `date`, `date-time`. |
| `step` | For a `number`: the smallest difference that matters, such as `0.01`. Needed for `below_min` and `above_max`; ask if the inputs don't say. |
| `needs` | Kinds of character the text must have: `lower`, `upper`, `digit`, `special`, `letter` |
| `unique` | `true` when the API refuses a repeated value, such as an account's email |
| `value` | A valid value quoted from the inputs, or a `{{variable}}`. Needed for a `pattern` or another `format`. |
| `include` | `false` leaves an optional field out of the valid data |

**Case:** `id`, `title`, `request`, `data`, `expected`. A case that can't be sent as an API request has `id`, `title` and
`not_run_reason` instead.

**Data row,** one entry in `data`: `{}` sends the valid data unchanged. Otherwise it has `title` and `changes`, and can
have its own `request`, `expected`, `auth` or `save`. `raw_body` replaces the whole body with exact text, for malformed
JSON.

**Auth:** `{"type": "bearer", "token_env_var": "CP_SERVICES_KW_TEAM_TOKEN"}`. The type is `none`, `bearer`, `api_key` or
`basic`. Name the variable `<APP>_<CALLER>_TOKEN` or `_KEY`, one for each kind of caller. An `api_key` needs
`header_name`. To test a wrong token, give that case `{"type": "bearer", "token": "invalid-token"}`.

**Using a response later:** `"save": {"order_id": "id"}` keeps `id` from the response in the variable `order_id`. List
the variable in `variables`, and put the case that saves it first. Services run in the order of
`requests`, and the cases of one service in the order of `cases`.

## 3 · Which rule for which test case

Every row starts from valid data and changes only what the test case is about.

| The test case is about | Rule |
|---|---|
| A valid request | `{}` |
| The smallest or largest allowed | `at_min`, `at_max` |
| Too short, too small | `below_min` |
| Too long, too large | `above_max` |
| An exact number of characters | `length`, with `length` |
| No digit, letter, special character… | `without`, with `kinds` |
| Left empty, or only spaces | `empty`, `blank` |
| Field not sent | `missing` |
| Null | `null` |
| A wrong data type | `wrong_type`, with `type` |
| A value that isn't in the allowed list | `not_in_enum` |
| A badly formed email, date or ID | `bad_format` |
| An unknown field | `extra_field` |
| A value the document gives | `value`, with `value` |

- Write a change as `{"field": "password", "rule": "below_min"}`. If the same name is in two places, write
  `query:id` or `body:id`.
- A limit case needs both sides: the limit itself (accepted) and just past it (refused). If the document has only one
  side, create that one and report the other as a gap.
- "Too short" with no limit in the inputs is a gap. Never pick a length.
- One test case can have several rows when they prove the same rule.
- A case that needs an earlier state (a locked account, an existing order) gets rows that create the state first, each
  with its own `expected`, and its own `request` when another service creates it. If the API can't create it, name the
  needed record as a variable.

## 4 · Data type checks

The script adds these for every field, without being asked: one row per wrong type.

| Field type | Sent instead |
|---|---|
| string | integer, boolean, array, object |
| integer | text, text holding a number, decimal, boolean, array, object |
| number | text, text holding a number, boolean, array, object |
| boolean | text, the text "true", integer, array, object |
| array | text, integer, boolean, object |
| object | text, integer, boolean, array |
| any body field that isn't `nullable: true` | null |

Query, path and header values are always sent as text, so there only integer, number and boolean fields are checked.

- `type_case` is the test case in the document that covers wrong data types. Without one, the rows get an ID made from
  the request's `id`, and are reported as having no test case.
- `type_expected` is the response the inputs state for a wrong type. If none is stated, ask; leave it out only if the user agrees.
- Null uses `type_expected` only when the field is `nullable: false`.
- Never set `"type_checks": false` unless the user asks.

## 5 · Expected results

| Key | What must be true |
|---|---|
| `status` | The exact status code |
| `outcome` | `success` (2xx) or `refused` (4xx), when the inputs say which one but give no code |
| `message_contains` | Text the message must hold |
| `body` | Exact values: `{"code": "INVALID_REQUEST"}` |
| `body_types` | Only the type, for values the server makes: `{"id": "string"}` |
| `body_absent` | Fields that must not be there |
| `headers` | Exact header values |
| `max_ms` | The longest allowed response time |
| `source` | Where the expected result is stated, or `user's answer`. |

- To check that the response returns what was sent, write `{"email": {"$sent": "email"}}`.
- "An error is shown" is not an expected result. With no status or value stated, ask. If the user agrees to leave it open, leave `expected` out: the check is skipped, and the row is reported.
- With an `envelope`, the checks read `statusCode`, `statusMessage` and `payload` from the reply when it has them, and
  otherwise the HTTP status and the whole body. `body` paths start inside `payload`.

**AJV checks in the Postman collection**
- Before sending: valid data must match the request schema, and data meant to break a stated rule must break it. The
  script makes this schema from `fields`. Data that breaks no stated rule, such as an empty text with no stated minimum,
  counts as matching.
- After the response: an accepted request is checked against `response_schema`, an error against `error_schema`.

## 6 · Variables and secrets

- A variable is written `{{name}}` and listed in `variables` as `name`, `value`, `description` and, when it is one,
  `"secret": true`. The script refuses a value for a secret.
- When the whole value is a variable and the field isn't a string, the value is sent as its own type, without quotes.
- `run_id` is added when a field is `unique`; change it before each new run so that the values are new to the API.
- Tokens and keys are never variables. They are environment variables, named in `auth`.
- A password that belongs only to the test data, such as one that is too short, isn't a secret.

## 7 · Checks before reporting

1. `document_case_ids` holds every ID in the document. Count them again in the document, not in the data spec.
2. Each row tests what its test case says, and changes nothing else.
3. Every field of every request is listed, with the type the inputs give.
4. Every address, limit, message and status can be found in the inputs.
5. Each `not_run_reason` is true: the case really can't be sent as an API request.
6. The script finished without problems, and the number of rows for each case is what you intended.
7. No secret is in the data spec or the collection.
8. Every question has an answer that the user really gave, and no fact rests on an assumption.

## 8 · Trying the scripts without test cases

Only when the user asks to try the scripts. The script writes the same kinds of check for every service in the workbook.
Find the inputs and ask for the folder as `.claude/shared/storage.md` says, then run from the folder that holds `.claude`:
```
python .claude/skills/qa-test-data/scripts/spec_from_workbook.py "<API workbook>" "<facts file>" "<agreed folder>/data-spec.json"
python .claude/skills/qa-test-data/scripts/generate_combinations.py "<agreed folder>/data-spec.json"
```
- The facts file holds what the workbook says only in sentences: allowed values, limits, stated errors. When the
  workbook changes, update it, with a `source` for each fact.
- A trial follows the same rule: no assumptions. Ask the user what the workbook doesn't state, and add it to the facts
  file only after the answer, with `user's answer` as its source.
- The IDs are made from the service and the kind of check, not from a test cases document.
- Say in the report that the data doesn't come from approved test cases.
