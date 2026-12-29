# Knowledge: Creating test data for API test cases

How to turn a test cases document into a data spec, which `scripts/generate_combinations.py` turns into a Postman
collection. Claude decides which rule each test case needs. The script makes the values, so the same data spec always
gives the same collection.

## 1 · Inputs

| Input | Where it comes from | Used for |
|---|---|---|
| Test cases document | A file or pasted text | Test case IDs, titles, conditions, expected results |
| Request and response payloads | The user, or `qa-workspace/inputs/`: an OpenAPI file, sample JSON, a Postman export | Method, path, field names, data types, limits, response fields |

- The document's Status must be `Approved`. `Draft`, any other status, or no status → stop. This applies to pasted text
  too.
- Use the IDs exactly as the document writes them, whatever their format.
- The document and the payloads disagree → ask which is right. Never choose quietly.
- **A sample payload shows a value, not a rule.** `"age": 30` suggests an integer, but not its limits or whether it is
  required. When only a sample is given, list the data types you read from it and ask the user to confirm them.
- Real personal data in a sample is not copied. Leave the value out and let the script make one.

## 2 · The data spec

`templates/input-format.json` is a complete example.

**Top level**

| Key | Meaning |
|---|---|
| `name` | Name of the collection |
| `source` | The test cases document it came from |
| `base_url` | Only if the inputs give it; otherwise `""` |
| `document_case_ids` | Every test case ID in the document. The script stops if one has no entry in `cases`. |
| `variables` | §6 |
| `requests` | Each API operation, described once |
| `cases` | Every test case, in the order they must run |

**Request:** `id`, `method`, `path` (`/users/{id}`), `headers`, `auth`, `fields`, `type_case` and `type_expected` (§4).

**Field**

| Key | Meaning |
|---|---|
| `path` | Name; nested fields as `address.city` or `items[0].qty`. List the parent object or array as its own field too. |
| `in` | `body` (default), `query`, `path` or `header` |
| `type` | `string`, `integer`, `number`, `boolean`, `array`, `object` |
| `nullable` | `true` or `false`, only when the inputs say so |
| `min_length`, `max_length`, `minimum`, `maximum`, `enum`, `pattern`, `format` | Limits, as the inputs give them. Formats the script can make: `email`, `uuid`, `date`, `date-time`. |
| `step` | For a `number`: the smallest difference that matters, such as `0.01` (the default) |
| `needs` | Kinds of character the text must have: `lower`, `upper`, `digit`, `special`, `letter` |
| `unique` | `true` when the API refuses a repeated value, such as an account's email |
| `value` | A valid value quoted from the inputs, or a `{{variable}}`. Needed for a `pattern` or another `format`. |
| `include` | `false` leaves an optional field out of the valid data |

**Case:** `id`, `title`, `scenario` (the folder in Postman), `request`, `data`, `expected`. A case that can't be sent as
an API request has `id`, `title` and `not_run_reason` instead.

**Data row,** one entry in `data`: `{}` sends the valid data unchanged. Otherwise it has `title` and `changes`, and can
have its own `expected`, `auth` or `save`. `raw_body` replaces the whole body with exact text, for malformed JSON.

**Auth:** `{"type": "none"}`, or `bearer` with `token_variable`, `basic` with `username_variable` and
`password_variable`, or `apikey` with `key` and `value_variable`. To test a wrong token, give that case
`{"type": "bearer", "token": "invalid-token"}`.

**Using a response later:** `"save": {"order_id": "id"}` keeps `id` from the response in the variable `order_id`. List
the variable in `variables`, and put the case that saves it first.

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
  with its own `expected`. If the API can't create it, name the needed record as a variable.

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
- `type_expected` is the response the inputs state for a wrong type. If none is stated, leave it out.
- Null uses `type_expected` only when the field is `nullable: false`.
- Never set `"type_checks": false` unless the user asks.

## 5 · Expected results

They become the checks Postman runs.

| Key | Checks |
|---|---|
| `status` | The exact status code |
| `body` | Exact values: `{"code": "INVALID_REQUEST"}` |
| `body_types` | Only the type, for values the server makes: `{"id": "string"}` |
| `body_absent` | Fields that must not be there |
| `headers` | Exact header values |
| `max_ms` | The longest allowed response time |
| `source` | Where the expected result is stated |

- To check that the response returns what was sent, write `{"email": {"$sent": "email"}}`.
- "An error is shown" is not an expected result. With no status or value stated, leave `expected` out: the request is
  still created, its check is skipped, and the row is reported.

## 6 · Variables and secrets

- `base_url` is always created. A `run_id` is added when a field is `unique`; change it before each new run so that the
  values are new to the API.
- Anything secret is listed as `{"key": "access_token", "secret": true}`. The script refuses a value for it.
- A password that belongs only to the test data, such as one that is too short, isn't a secret.
- Give every variable a `description` that says what to fill in.

## 7 · Checks before reporting

1. `document_case_ids` holds every ID in the document. Count them again in the document, not in the data spec.
2. Each row tests what its test case says, and changes nothing else.
3. Every field of every request is listed, with the type the inputs give.
4. Every limit, message, status and path can be found in the inputs.
5. Each `not_run_reason` is true: the case really can't be sent as an API request.
6. The script finished without problems, and the number of rows for each case is what you intended.
7. No secret is in either file.
