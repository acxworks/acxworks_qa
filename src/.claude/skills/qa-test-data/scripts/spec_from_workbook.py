"""Write a data spec for every service in an API workbook, without a test cases document. For trying the scripts.

Usage:
    python spec_from_workbook.py <workbook.xlsx> <facts.json> <folder>/data-spec.json

The workbook gives the services, addresses, sample payloads and responses. The facts file holds what the workbook says
only in sentences (allowed values, limits, stated errors), each with its source. The checks per service are always the
same: valid, missing, empty, blank, allowed and refused values, limits, format, extra field, malformed JSON, no token,
wrong token and wrong caller. An expected result is given only when the workbook or the facts state it.
"""
import copy
import json
import os
import sys
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
from read_api_workbook import as_records, read_sheets  # noqa: E402

KINDS = {str: "string", bool: "boolean", int: "integer", float: "number", list: "array", dict: "object"}


def parse(text):
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def fields_of(sample, prefix=""):
    """Each field of a sample payload, with its type and value. Emails are left for the script to make."""
    fields = []
    for name, value in sample.items():
        field = {"path": prefix + name, "type": KINDS[type(value)]}
        if isinstance(value, dict):
            fields += [field] + fields_of(value, f"{prefix}{name}.")
            continue
        if isinstance(value, str) and "@" in value:
            field["format"] = "email"
        else:
            field["value"] = value
        fields.append(field)
    return fields


def schema_of(value, optional=(), nullable=()):
    """JSON Schema of a sample response: the types, and the fields it shows. '...' in the sample means anything."""
    if isinstance(value, dict):
        shown = {name: item for name, item in value.items() if name != "..."}
        schema = {"type": "object", "properties": {}}
        for name, item in shown.items():
            part = schema_of(item, optional, nullable)
            if name in nullable and "type" in part:
                part["type"] = [part["type"], "null"]
            schema["properties"][name] = part
        required = [name for name in shown if name not in optional]
        if required:
            schema["required"] = required
        return schema
    if isinstance(value, list):
        return {"type": "array", "items": schema_of(value[0], optional, nullable)} if value else {"type": "array"}
    return {} if value is None else {"type": KINDS[type(value)]}


def make_request(request_id, record, endpoint, auth, facts):
    address = urlsplit(endpoint["Base path"])
    method, path = endpoint["Endpoint"].split()
    known = facts["services"].get(request_id, {})
    sample = known.get("sample", parse(record.get("Request (JSON)"))) or {}
    fields = {field["path"]: field for field in fields_of(sample)}
    for name, extra in known.get("fields", {}).items():
        extra = {key: value for key, value in extra.items() if key != "source"}
        field = fields.setdefault(name, {"path": name})
        if extra.get("unique"):
            field.pop("value", None)
        field.update(extra)
    request = {
        "id": request_id, "api_url": f"{address.scheme}://{address.netloc}", "base_path": address.path,
        "method": method, "path": path, "service": record["Service"], "service_status": record.get("Status", ""),
        "envelope": {"service": record["Service"], "payload": "$payload"}, "auth": auth, "fields": list(fields.values()),
        "samples": [sample],
    }
    response = known.get("response")
    if response is None:
        shown = parse(record.get("Response"))
        response = schema_of(shown, known.get("response_optional", ()), known.get("response_nullable", ())) \
            if shown is not None else None
    if response:
        request["response_schema"] = response
    error = facts["error_schemas"].get(request_id.split(".")[0])
    if error:
        request["error_schema"] = {"statuses": error["statuses"], "schema": error["schema"]}
    return request


def make_cases(request, record, callers, facts):
    known = facts["services"].get(request["id"], {})
    fields = [field for field in request["fields"] if field.get("include", True)]
    texts = [field for field in fields if field["type"] == "string"]
    cases = []

    def case(suffix, title, data, expected=None):
        if data:
            entry = {"id": f"{request['id']}-{suffix}", "title": title, "request": request["id"], "data": data}
            if expected:
                entry["expected"] = expected
            cases.append(entry)

    def rows(rule, chosen, group):
        """One row per field; a row has an expected result only when one is stated for that field."""
        stated = known.get(group, {})
        return [{"changes": [{"field": f["path"], "rule": rule}],
                 **({"expected": stated[f["path"]]} if f["path"] in stated else {})} for f in chosen]

    valid = {"save": known["save"]} if "save" in known else {}
    case("VALID", "Valid request", [valid], known.get("valid_expected", {
        "outcome": "success", "source": "workbook, Response"}))
    for extra in known.get("cases", []):
        case(extra["id"], extra["title"], extra["data"], extra.get("expected"))
    others = [{"title": f"{f['path']} is {value}", "changes": [{"field": f["path"], "value": value}]}
              for f in fields for value in f.get("enum", [])[1:] if f["path"] not in known.get("enum_covered", [])]
    case("ALLOWED", "Every other allowed value", others, {"outcome": "success", "source": "workbook, allowed values"})
    case("NOT_ALLOWED", "A value that isn't allowed", rows("not_in_enum", [f for f in fields if f.get("enum")], "not_allowed"))
    case("MISSING", "Field not sent", rows("missing", fields, "missing"))
    case("EMPTY", "Field sent empty", rows("empty", [f for f in fields if f["type"] in ("string", "array", "object")], "empty"))
    case("BLANK", "Field sent with only spaces", rows("blank", texts, "blank"))
    case("FORMAT", "Badly formed value", rows("bad_format", [f for f in texts if f.get("format")], "bad_format"))
    if fields:
        case("NO_DATA", "No fields sent", [{"changes": [{"field": f["path"], "rule": "missing"} for f in fields
                                                        if "." not in f["path"]]}])
    case("EXTRA", "Unknown field sent", [{"changes": [{"field": "unexpectedField", "rule": "extra_field"}]}])
    text = json.dumps({"service": request["service"], "payload": "@"})
    case("MALFORMED", "Malformed JSON", [{"raw_body": text.replace('"@"}', "{")}])
    if request["auth"]["type"] != "none":
        refused = {"outcome": "refused", "source": "workbook, API Endpoints: API"}
        case("NO_TOKEN", "No token or key", [{"auth": {"type": "none"}}], refused)
        case("WRONG_TOKEN", "Wrong token or key", [{"auth": {
            **{k: v for k, v in request["auth"].items() if k != "token_env_var"}, "token": "invalid-token"}}], refused)
    case("WRONG_CALLER", "Caller who may not use this service",
         [{"title": name, "auth": {"type": "bearer", "token_env_var": token}} for name, token in callers],
         {"outcome": "refused", "source": "workbook, Called by"})
    return cases


def main(workbook, facts_file, target):
    with open(facts_file, encoding="utf-8-sig") as file:
        facts = json.load(file)
    sheets = {name: as_records(rows) for name, rows in read_sheets(workbook)}
    endpoints = {(row["App"], row["API"]): row for row in sheets["API Endpoints"]}
    admin, team = facts["tokens"]["tenant_admin"], facts["tokens"]["kw_team"]
    requests, cases = [], []
    for app, records in sheets.items():
        for record in records:
            if "Service" not in record:
                continue
            routes, called_by = [], record.get("Called by", "")
            for (name, kind), endpoint in endpoints.items():
                if name != app:
                    continue
                if kind.startswith("Internal"):
                    routes.append(("", endpoint, facts["internal_auth"], []))
                elif kind.startswith("Public"):
                    if "Guest (public)" in called_by:
                        routes.append((".public", endpoint, {"type": "none"}, []))
                else:
                    any_user = "Any signed-in user" in called_by
                    wrong = [] if any_user or "Tenant Admin" in called_by else [("Tenant Admin", admin)]
                    wrong += [] if any_user or "KW Team" in called_by else [("KW Team", team)]
                    token = admin if any_user or "Tenant Admin" in called_by else team
                    routes.append(("", endpoint, {"type": "bearer", "token_env_var": token}, wrong))
            for suffix, endpoint, auth, wrong in routes:
                request_id = f"{app}.{record['Service']}{suffix}"
                request = make_request(request_id, record, endpoint, copy.deepcopy(auth), facts)
                requests.append(request)
                cases += make_cases(request, record, wrong, facts)
    unknown = sorted(set(facts["services"]) - {request["id"] for request in requests})
    if unknown:
        sys.exit(f"In the facts but not in the workbook: {', '.join(unknown)}")
    name = os.path.basename(os.path.dirname(os.path.abspath(target)))
    spec = {"name": name, "source": f"{os.path.basename(workbook)} only; no test cases document",
            "document_case_ids": [case["id"] for case in cases], "variables": facts.get("variables", []),
            "requests": requests, "cases": cases}
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as file:
        json.dump(spec, file, indent=2, ensure_ascii=False)
        file.write("\n")
    print(f"Wrote {target}: {len(requests)} requests, {len(cases)} test cases")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
