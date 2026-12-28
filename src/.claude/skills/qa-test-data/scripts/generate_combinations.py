"""Generate test data from a data spec and write it as a Postman collection (v2.1).

Usage:
    python generate_combinations.py <data-spec.json> <output.postman_collection.json>

The spec says which rule each test case needs; this script makes the values. It uses no random values, dates or
times, so the same spec always gives the same file. If the spec has a mistake, every mistake is listed and nothing
is written. The spec format is in ../knowledge/test-data-writing.md, with an example in ../templates/input-format.json.
"""
import base64
import copy
import json
import os
import re
import sys
import uuid
from urllib.parse import quote

SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "acxworks-qa/qa-test-data")
PLACES = ("body", "query", "path", "header")
TYPES = ("string", "integer", "number", "boolean", "array", "object")
CHARS = {
    "lower": "abcdefghijkmnpqrstuvwxyz",
    "upper": "ABCDEFGHJKLMNPQRSTUVWXYZ",
    "digit": "23456789",
    "special": "!@#$%*?",
}
VARIABLE = re.compile(r"\{\{([^{}]+)\}\}")
WHOLE_VARIABLE = re.compile(r"^\{\{[^{}]+\}\}$")
RULES = (
    "value", "length", "below_min", "at_min", "at_max", "above_max", "without", "empty", "blank", "missing", "null",
    "wrong_type", "not_in_enum", "bad_format", "extra_field",
)
WRONG_TYPES = {
    "string": [("integer", 12345), ("boolean", True), ("array", ["text"]), ("object", {"key": "value"})],
    "integer": [("string", "text"), ("numeric string", "12345"), ("decimal", 1.5), ("boolean", True),
                ("array", [1]), ("object", {"key": 1})],
    "number": [("string", "text"), ("numeric string", "123.45"), ("boolean", True), ("array", [1]),
               ("object", {"key": 1})],
    "boolean": [("string", "text"), ("boolean string", "true"), ("integer", 1), ("array", [True]),
                ("object", {"key": True})],
    "array": [("string", "text"), ("integer", 12345), ("boolean", True), ("object", {"key": "value"})],
    "object": [("string", "text"), ("integer", 12345), ("boolean", True), ("array", ["text"])],
}
# Outside the body everything is sent as text, so only values that can't be read as the type are wrong.
WRONG_TEXT = {
    "integer": [("string", "text"), ("decimal", "1.5")],
    "number": [("string", "text")],
    "boolean": [("string", "text")],
}
BAD_FORMATS = {"email": "not-an-email", "uuid": "not-a-uuid", "date": "2030-13-45", "date-time": "not-a-date-time"}


class SpecError(Exception):
    pass


# --- values -------------------------------------------------------------------------------------------------------

def is_variable(value):
    return isinstance(value, str) and bool(WHOLE_VARIABLE.match(value))


def make_text(length, needs=(), without=()):
    """Text of an exact length, holding each needed kind of character and none of the banned kinds."""
    banned = set()
    for kind in without:
        banned |= {"lower", "upper"} if kind == "letter" else {kind}
    wanted = []
    for kind in needs:
        kind = "lower" if kind == "letter" else kind
        if kind in banned:
            continue
        wanted.append(CHARS[kind][0])
    fill = next((CHARS[k] for k in ("lower", "upper", "digit", "special") if k not in banned), None)
    if fill is None:
        raise SpecError("'without' bans every kind of character")
    text = "".join(wanted)
    text += "".join(fill[i % len(fill)] for i in range(max(0, length - len(text))))
    return text[:length]


def make_email(length):
    domain = "@example.com"
    if length <= len(domain):
        raise SpecError(f"an email of {length} characters can't be made; give the value")
    return make_text(length - len(domain)) + domain


def text_of_length(field, length, without=()):
    if length < 0:
        raise SpecError("length can't be below 0")
    if field.get("format") == "email" and not without:
        return make_email(length)
    if field.get("format") or field.get("pattern") or field.get("enum"):
        raise SpecError(f"{field['path']} has a format, pattern or enum; give the value")
    return make_text(length, field.get("needs", ()), without)


def valid_value(field, row_number):
    """A value that meets every rule of the field."""
    if "value" in field:
        return copy.deepcopy(field["value"])
    kind, fmt = field["type"], field.get("format")
    if field.get("enum"):
        return field["enum"][0]
    if field.get("pattern"):
        raise SpecError(f"{field['path']} has a pattern; give a valid value")
    if kind == "string":
        if fmt == "email":
            return f"qa.{{{{run_id}}}}.{row_number:04d}@example.com" if field.get("unique") else "qa.user@example.com"
        if fmt == "uuid":
            return str(uuid.uuid5(NAMESPACE, f"{field['path']}/{row_number if field.get('unique') else 0}"))
        if fmt == "date":
            return "2030-01-15"
        if fmt == "date-time":
            return "2030-01-15T10:30:00Z"
        if fmt:
            raise SpecError(f"{field['path']} has format '{fmt}'; give a valid value")
        needs = field.get("needs", ())
        length = max(field.get("min_length", 0), 8, len(needs))
        length = min(length, field.get("max_length", length))
        text = make_text(length, needs)
        return f"{text}{{{{run_id}}}}x{row_number:04d}" if field.get("unique") else text
    if kind in ("integer", "number"):
        return field.get("minimum", field.get("maximum", 1))
    if kind == "boolean":
        return True
    return [] if kind == "array" else {}


def limit_value(field, rule):
    """A value on, just inside or just outside a limit."""
    low = rule in ("below_min", "at_min")
    if field["type"] == "string":
        key, step = ("min_length" if low else "max_length"), 1
    elif field["type"] in ("integer", "number"):
        key = "minimum" if low else "maximum"
        step = 1 if field["type"] == "integer" else field.get("step", 0.01)
    else:
        raise SpecError(f"rule '{rule}' needs a string or a number, and {field['path']} is {field['type']}")
    if key not in field:
        raise SpecError(f"rule '{rule}' needs '{key}' on {field['path']}")
    limit = field[key] + {"below_min": -step, "above_max": step}.get(rule, 0)
    if field["type"] == "string":
        return text_of_length(field, limit)
    return round(limit, 10) if isinstance(limit, float) else limit


def problem_with(field, value):
    """Why a value given as valid breaks the field's own rules, or None."""
    if is_variable(value) or value is None:
        return None
    kind = field["type"]
    right = {
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "boolean": isinstance(value, bool), "array": isinstance(value, list), "object": isinstance(value, dict),
    }[kind]
    if not right:
        return f"is not of type {kind}"
    if field.get("enum") and value not in field["enum"]:
        return "is not in the enum"
    if kind == "string" and not VARIABLE.search(value):
        if len(value) < field.get("min_length", 0):
            return "is shorter than min_length"
        if len(value) > field.get("max_length", len(value)):
            return "is longer than max_length"
        if field.get("pattern") and not re.search(field["pattern"], value):
            return "doesn't match the pattern"
    if kind in ("integer", "number"):
        if value < field.get("minimum", value) or value > field.get("maximum", value):
            return "is outside minimum and maximum"
    return None


# --- request data -------------------------------------------------------------------------------------------------

def steps_of(path):
    """'items[0].qty' -> ['items', 0, 'qty']"""
    steps = [int(n) if n else name for name, n in re.findall(r"([^.\[\]]+)|\[(\d+)\]", path)]
    if not steps:
        raise SpecError(f"'{path}' is not a field path")
    return steps


def set_at(root, path, value):
    steps, node = steps_of(path), root
    for here, following in zip(steps, steps[1:]):
        empty = [] if isinstance(following, int) else {}
        if isinstance(here, int):
            while len(node) <= here:
                node.append(None)
            if node[here] is None:
                node[here] = empty
        elif node.get(here) is None:
            node[here] = empty
        node = node[here]
    last = steps[-1]
    if isinstance(last, int):
        while len(node) <= last:
            node.append(None)
    node[last] = value


def remove_at(root, path):
    steps, node = steps_of(path), root
    for step in steps[:-1]:
        node = node[step]
    del node[steps[-1]]


def find_field(request, name):
    place, _, path = name.partition(":") if name.split(":")[0] in PLACES and ":" in name else ("", "", name)
    found = [f for f in request["fields"] if f["path"] == path and place in ("", f["in"])]
    if len(found) != 1:
        why = "is not a field of" if not found else "is in more than one place; write body:, query:, path: or header: before it in"
        raise SpecError(f"'{name}' {why} request '{request['id']}'")
    return found[0]


def valid_data(request, row_number):
    data = {place: {} for place in PLACES}
    # Shallow paths first, so that a list or object exists before its own fields are set.
    for field in sorted(request["fields"], key=lambda f: len(steps_of(f["path"])) if f["in"] == "body" else 0):
        if field.get("include", True):
            value = valid_value(field, row_number)
            problem = problem_with(field, value)
            if problem:
                raise SpecError(f"the valid value of {field['path']} {problem}")
            if field["in"] == "body":
                set_at(data["body"], field["path"], value)
            else:
                data[field["in"]][field["path"]] = value
    return data


def apply_change(request, data, change):
    """Apply one change to the data and return its description."""
    rule = change.get("rule", "value")
    if rule not in RULES:
        raise SpecError(f"rule '{rule}' is not one of: {', '.join(RULES)}")
    if rule == "extra_field":
        field = {"path": change["field"], "in": "body", "type": "string"}
        value, note = change.get("value", "unexpected"), "extra field"
    else:
        field = find_field(request, change["field"])
        value, note = None, rule.replace("_", " ")
        if rule == "value":
            if "value" not in change:
                raise SpecError(f"the change to '{change['field']}' has no value")
            value = change["value"]
            note = "= " + json.dumps(value, ensure_ascii=False)
        elif rule == "length":
            value, note = text_of_length(field, change["length"]), f"{change['length']} characters"
        elif rule in ("below_min", "at_min", "at_max", "above_max"):
            value = limit_value(field, rule)
            note += f" ({len(value)} characters)" if isinstance(value, str) else f" ({value})"
        elif rule == "without":
            kinds = change["kinds"]
            unknown = [k for k in kinds if k not in CHARS and k != "letter"]
            if unknown:
                raise SpecError(f"unknown kind of character: {', '.join(unknown)}")
            length = max(field.get("min_length", 0), 8)
            value = text_of_length(field, min(length, field.get("max_length", length)), kinds)
            note = "without " + ", ".join(kinds)
        elif rule == "empty":
            value = {"array": [], "object": {}}.get(field["type"], "")
        elif rule == "blank":
            value = " " * max(field.get("min_length", 0), 1)
        elif rule == "wrong_type":
            options = dict(wrong_types(field))
            if change.get("type") not in options:
                raise SpecError(f"wrong_type for {field['path']} must be one of: {', '.join(options) or 'none'}")
            value, note = options[change["type"]], f"sent as {change['type']}"
        elif rule == "not_in_enum":
            if not field.get("enum"):
                raise SpecError(f"{field['path']} has no enum")
            value = max(v for v in field["enum"]) + 1 if field["type"] == "integer" else "NOT_IN_ENUM"
        elif rule == "bad_format":
            if field.get("format") not in BAD_FORMATS:
                raise SpecError(f"give the badly formatted value for {field['path']}")
            value = BAD_FORMATS[field["format"]]
    if rule == "missing":
        if field["in"] == "path":
            raise SpecError(f"{field['path']} is part of the address, so it can't be missing")
        try:
            remove_at(data["body"], field["path"]) if field["in"] == "body" else data[field["in"]].pop(field["path"])
        except (KeyError, IndexError, TypeError):
            raise SpecError(f"{field['path']} isn't in the valid data, so it can't be removed")
    elif field["in"] == "body":
        set_at(data["body"], field["path"], value)
    else:
        if value is None:
            raise SpecError(f"{field['path']} is sent as text, so it can't be null")
        data[field["in"]][field["path"]] = value
    return f"{field['path']} {note}"


def wrong_types(field):
    if field["in"] == "body":
        return WRONG_TYPES[field["type"]]
    return WRONG_TEXT.get(field["type"], [])


# --- Postman ------------------------------------------------------------------------------------------------------

def as_text(value):
    return value if isinstance(value, str) else json.dumps(value)


def for_url(value):
    """Encode a value for the address, leaving {{variables}} as they are."""
    parts = re.split(r"(\{\{[^{}]+\}\})", as_text(value))
    return "".join(p if VARIABLE.fullmatch(p) else quote(p, safe="") for p in parts)


def body_text(request, body):
    """JSON text of the body. A {{variable}} in a field that isn't a string is sent without quotes."""
    body = copy.deepcopy(body)
    for field in request["fields"]:
        if field["in"] != "body" or field["type"] == "string":
            continue
        node = body
        try:
            for step in steps_of(field["path"])[:-1]:
                node = node[step]
            last = steps_of(field["path"])[-1]
            if is_variable(node[last]):
                node[last] = f"@@raw:{node[last]}@@"
        except (KeyError, IndexError, TypeError):
            continue
    text = json.dumps(body, indent=2, ensure_ascii=False)
    return re.sub(r'"@@raw:(\{\{[^{}]+\}\})@@"', r"\1", text)


def make_auth(auth):
    kind = auth.get("type", "none")

    def entry(key, value):
        return {"key": key, "value": value, "type": "string"}

    def setting(name):
        if name in auth:
            return auth[name]
        if f"{name}_variable" in auth:
            return "{{" + auth[f"{name}_variable"] + "}}"
        raise SpecError(f"auth '{kind}' needs {name}_variable")

    if kind == "none":
        return {"type": "noauth"}
    if kind == "bearer":
        return {"type": "bearer", "bearer": [entry("token", setting("token"))]}
    if kind == "basic":
        return {"type": "basic",
                "basic": [entry("username", setting("username")), entry("password", setting("password"))]}
    if kind == "apikey":
        if "key" not in auth:
            raise SpecError("auth 'apikey' needs key, the name of the header or query parameter")
        return {"type": "apikey", "apikey": [entry("key", auth["key"]), entry("value", setting("value")),
                                             entry("in", auth.get("in", "header"))]}
    raise SpecError(f"auth type '{kind}' is not one of: none, bearer, basic, apikey")


def make_tests(expected, data, request, save):
    """Postman test script. With nothing stated to check, the test is skipped, so it can never pass by itself."""
    def js(value):
        return json.dumps(value)

    def sent(value):
        if isinstance(value, dict) and set(value) == {"$sent"}:
            field = find_field(request, value["$sent"])
            if field["in"] != "body":
                return data[field["in"]][field["path"]]
            node = data["body"]
            for step in steps_of(field["path"]):
                node = node[step]
            return node
        return value

    def test(name, *lines):
        return [f"pm.test({js(name)}, function () {{"] + [f"    {line}" for line in lines] + ["});"]

    expected = expected or {}
    unknown = set(expected) - {"status", "body", "body_types", "body_absent", "headers", "max_ms", "source"}
    if unknown:
        raise SpecError(f"unknown expected result: {', '.join(sorted(unknown))}")
    lines = []
    if "status" in expected:
        if not isinstance(expected["status"], int):
            raise SpecError("expected status must be one whole number")
        lines += test(f"Status is {expected['status']}", f"pm.response.to.have.status({expected['status']});")
    for path, value in expected.get("body", {}).items():
        value = sent(value)
        wanted = js(value)
        if isinstance(value, str) and VARIABLE.search(value):
            wanted = f"pm.variables.replaceIn({wanted})"
        lines += test(f"Body: {path} is {json.dumps(value, ensure_ascii=False)}",
                      f"pm.expect(_.get(pm.response.json(), {js(path)})).to.eql({wanted});")
    for path, kind in expected.get("body_types", {}).items():
        if kind not in TYPES:
            raise SpecError(f"body_types: '{kind}' is not a type")
        value = f"_.get(pm.response.json(), {js(path)})"
        check = f"pm.expect(Number.isInteger({value})).to.eql(true);" if kind == "integer" \
            else f"pm.expect({value}).to.be.a({js(kind)});"
        lines += test(f"Body: {path} is of type {kind}", check)
    for path in expected.get("body_absent", []):
        lines += test(f"Body: {path} is absent", f"pm.expect(_.has(pm.response.json(), {js(path)})).to.eql(false);")
    for name, value in expected.get("headers", {}).items():
        lines += test(f"Header: {name} is {value}", f"pm.expect(pm.response.headers.get({js(name)})).to.eql({js(value)});")
    if "max_ms" in expected:
        lines += test(f"Response takes at most {expected['max_ms']} ms",
                      f"pm.expect(pm.response.responseTime).to.be.at.most({js(expected['max_ms'])});")
    stated = bool(lines)
    if not stated:
        lines = ['pm.test.skip("Expected result not stated in the test cases", function () {});']
    for name, path in (save or {}).items():
        lines += [f"if (pm.response.code < 400) {{ pm.collectionVariables.set({js(name)}, "
                  f"_.get(pm.response.json(), {js(path)})); }}"]
    return lines, stated


def make_item(collection, request, data_id, title, data, auth, tests, notes, raw_body=None):
    path = request["path"]
    for name, value in data["path"].items():
        if "{" + name + "}" not in path:
            raise SpecError(f"the path of request '{request['id']}' has no {{{name}}}")
        path = re.sub(r"(?<!\{)\{" + re.escape(name) + r"\}(?!\})", lambda _: for_url(value), path)
    left = re.search(r"(?<!\{)\{([^{}]+)\}(?!\})", path)
    if left:
        raise SpecError(f"request '{request['id']}' has no path field for {{{left.group(1)}}}")
    query = [{"key": k, "value": for_url(v)} for k, v in data["query"].items()]
    raw = "{{base_url}}" + path + ("?" + "&".join(f"{q['key']}={q['value']}" for q in query) if query else "")
    url = {"raw": raw, "host": ["{{base_url}}"], "path": path.strip("/").split("/")}
    if query:
        url["query"] = query
    headers = {**request.get("headers", {}), **data["header"]}
    result = {"method": request["method"], "auth": make_auth(auth), "url": url, "description": "\n".join(notes)}
    if raw_body is not None or any(f["in"] == "body" for f in request["fields"]):
        if not any(h.lower() == "content-type" for h in headers):
            headers = {"Content-Type": "application/json", **headers}
        result["body"] = {"mode": "raw", "raw": raw_body if raw_body is not None else body_text(request, data["body"]),
                          "options": {"raw": {"language": "json"}}}
    result["header"] = [{"key": k, "value": as_text(v)} for k, v in headers.items()]
    return {
        "id": str(uuid.uuid5(NAMESPACE, f"{collection}/{data_id}")),
        "name": f"{data_id} · {title}",
        "event": [{"listen": "test", "script": {"type": "text/javascript", "exec": tests}}],
        "request": result,
        "response": [],
    }


# --- the whole collection -----------------------------------------------------------------------------------------

def check_shape(spec):
    """Mistakes that would stop the rest of the script from reading the spec."""
    errors = []

    def need(where, thing, *keys):
        missing = [k for k in keys if k not in thing]
        if missing:
            errors.append(f"{where}: missing {', '.join(missing)}")
        return not missing

    if not need("spec", spec, "name", "document_case_ids", "requests", "cases"):
        return errors
    ids = set()
    for request in spec["requests"]:
        if not need(f"request {request.get('id', '?')}", request, "id", "method", "path", "fields"):
            continue
        if request["id"] in ids:
            errors.append(f"request {request['id']}: used twice")
        ids.add(request["id"])
        seen = set()
        for field in request["fields"]:
            field.setdefault("in", "body")
            where = f"request {request['id']}, field {field.get('path', '?')}"
            if not need(where, field, "path", "type"):
                continue
            if field["in"] not in PLACES:
                errors.append(f"{where}: 'in' must be one of {', '.join(PLACES)}")
            if field["type"] not in TYPES:
                errors.append(f"{where}: 'type' must be one of {', '.join(TYPES)}")
            if any(k not in CHARS and k != "letter" for k in field.get("needs", [])):
                errors.append(f"{where}: 'needs' can hold {', '.join(CHARS)}, letter")
            if (field["in"], field["path"]) in seen:
                errors.append(f"{where}: listed twice")
            seen.add((field["in"], field["path"]))
    seen = set()
    for case in spec["cases"]:
        where = f"case {case.get('id', '?')}"
        if not need(where, case, "id", "title"):
            continue
        if case["id"] in seen:
            errors.append(f"{where}: listed twice")
        seen.add(case["id"])
        if "not_run_reason" in case:
            continue
        if need(where, case, "request", "data"):
            if case["request"] not in ids:
                errors.append(f"{where}: request '{case['request']}' doesn't exist")
            if not case["data"]:
                errors.append(f"{where}: has no data")
    listed = spec["document_case_ids"]
    errors += [f"case {i}: is in the test cases document but not in the spec" for i in listed if i not in seen]
    errors += [f"case {i}: is in the spec but not in the test cases document" for i in seen if i not in listed]
    for request in spec["requests"]:
        if request.get("type_case") and request["type_case"] not in seen:
            errors.append(f"request {request.get('id')}: type_case '{request['type_case']}' doesn't exist")
    return errors


def build(spec):
    errors = check_shape(spec)
    if errors:
        return None, errors, None
    name = spec["name"]
    requests = {r["id"]: r for r in spec["requests"]}
    folders, counts, unstated, row_number = {}, {}, [], 0

    def add_row(folder, owner, request, title, changes, expected, notes, auth=None, save=None, raw_body=None):
        nonlocal row_number
        row_number += 1
        counts[owner] = counts.get(owner, 0) + 1
        data_id = f"{owner}-D{counts[owner]:02d}"
        try:
            data = valid_data(request, row_number)
            done = [apply_change(request, data, change) for change in changes]
            tests, stated = make_tests(expected, data, request, save)
            title = title or "; ".join(done) or "valid data"
            notes = notes + [f"Data: {'; '.join(done) or 'valid data'}"]
            notes += [f"Expected result from: {expected['source']}"] if (expected or {}).get("source") else []
            item = make_item(name, request, data_id, title, data, auth or request.get("auth", {}), tests, notes, raw_body)
        except (SpecError, KeyError, TypeError, IndexError, AttributeError) as error:
            text = str(error) if isinstance(error, SpecError) else f"{type(error).__name__}: {error}"
            errors.append(f"{data_id}: {text}")
            return
        if not stated:
            unstated.append(data_id)
        folders.setdefault(folder, []).append(item)

    skipped = []
    for case in spec["cases"]:
        if "not_run_reason" in case:
            skipped.append((case["id"], case["title"], case["not_run_reason"]))
            continue
        for row in case["data"]:
            title = case["title"] + (f" — {row['title']}" if row.get("title") else "")
            add_row(case.get("scenario") or "Test cases", case["id"], requests[case["request"]], title,
                    row.get("changes", []), row.get("expected", case.get("expected")),
                    [f"Test case: {case['id']} {case['title']}"], row.get("auth", case.get("auth")),
                    row.get("save", case.get("save")), row.get("raw_body"))

    type_rows, no_case = 0, []
    for request in spec["requests"]:
        if request.get("type_checks", True) is False:
            continue
        owner = request.get("type_case") or f"{request['id']}-TYPE"
        before = row_number
        for field in request["fields"]:
            if not field.get("include", True):
                continue
            where = field["in"] + ":" + field["path"]
            checks = [({"field": where, "rule": "wrong_type", "type": kind}, f"{field['path']} sent as {kind}",
                       request.get("type_expected")) for kind, _ in wrong_types(field)]
            if field["in"] == "body" and field.get("nullable") is not True:
                # Null is only known to be wrong when the source says the field can't be null.
                known = request.get("type_expected") if field.get("nullable") is False else None
                checks.append(({"field": where, "rule": "null"}, f"{field['path']} sent as null", known))
            for change, title, expected in checks:
                add_row("Data type checks", owner, request, title, [change], expected,
                        [f"Data type check of {field['path']} ({field['type']})"])
        type_rows += row_number - before
        if row_number > before and not request.get("type_case"):
            no_case.append(owner)
    if not folders and not errors:
        errors.append("there is nothing to run: no case has data")

    variables = {"base_url": {"key": "base_url", "value": spec.get("base_url", ""), "type": "string"}}
    for variable in spec.get("variables", []):
        if variable.get("secret") and variable.get("value"):
            errors.append(f"variable {variable['key']}: is a secret, so its value must be left empty")
        variables[variable["key"]] = {
            "key": variable["key"], "value": "" if variable.get("secret") else str(variable.get("value", "")),
            "type": "string", "description": variable.get("description", "")}
    used = set(VARIABLE.findall(json.dumps(folders)))
    if "run_id" in used and "run_id" not in variables:
        variables["run_id"] = {"key": "run_id", "value": "1", "type": "string",
                               "description": "Part of every value that must be unique. Change it before each new run."}
    for variable in sorted(used - set(variables)):
        errors.append(f"variable {variable}: is used but not listed in variables")
    if errors:
        return None, errors, None

    about = [f"Test data for: {name}", f"Test cases from: {spec.get('source', 'not stated')}"]
    if skipped:
        about += ["", "Not in this collection:"] + [f"- {i} {title}: {reason}" for i, title, reason in skipped]
    collection = {
        "info": {"_postman_id": str(uuid.uuid5(NAMESPACE, name)), "name": name, "description": "\n".join(about),
                 "schema": SCHEMA},
        "item": [{"name": folder, "item": items} for folder, items in folders.items()],
        "variable": list(variables.values()),
    }
    report = {
        "requests": row_number, "type_rows": type_rows, "counts": counts, "skipped": skipped, "unstated": unstated,
        "no_case": no_case, "fill_in": [v["key"] for v in variables.values() if v["value"] == ""],
    }
    return collection, [], report


def main(source, target):
    try:
        with open(source, encoding="utf-8-sig") as file:
            spec = json.load(file)
    except (OSError, ValueError) as error:
        sys.exit(f"Can't read {source}: {error}")
    collection, errors, report = build(spec)
    if errors:
        print(f"Nothing written. {len(errors)} problem(s) in {source}:")
        for error in errors:
            print(f"- {error}")
        sys.exit(1)
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as file:
        json.dump(collection, file, indent=2, ensure_ascii=False)
        file.write("\n")

    print(f"Wrote {target}")
    print(f"Requests: {report['requests']} ({report['type_rows']} data type checks)")
    print("Rows per test case: " + ", ".join(f"{i}={n}" for i, n in report["counts"].items()))
    for title, rows in (
        ("Not in the collection", [f"{i} {t}: {r}" for i, t, r in report["skipped"]]),
        ("Expected result not stated, so the check is skipped", report["unstated"]),
        ("Data type checks with no test case in the document", report["no_case"]),
        ("Fill in before running", report["fill_in"]),
    ):
        if rows:
            print(f"{title} ({len(rows)}):")
            for row in rows:
                print(f"- {row}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
