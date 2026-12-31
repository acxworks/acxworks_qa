"""Generate API test data from a data spec: one Postman collection, saved next to the spec.

Usage:
    python generate_combinations.py <folder>/data-spec.json

The spec says which rule each test case needs; this script makes the values. It uses no random values, dates or
times, so the same spec always gives the same file. If the spec has a mistake, every mistake is listed and nothing
is written. The spec format is in ../knowledge/test-data-writing.md, with an example in ../templates/input-format.json.
"""
import copy
import json
import os
import re
import sys
import uuid

sys.dont_write_bytecode = True
from postman_collection import envelope_schema, make_collection  # noqa: E402

NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "acxworks-qa/qa-test-data")
PLACES = ("body", "query", "path", "header")
TYPES = ("string", "integer", "number", "boolean", "array", "object")
AUTH_TYPES = ("none", "bearer", "api_key", "basic")
AUTH_KEYS = {"type", "token_env_var", "header_name", "token"}
WRONG_TOKEN = "invalid-token"
CHECKS = ("status", "outcome", "message_contains", "body", "body_types", "body_absent", "headers", "max_ms")
# Formats and kinds of character as patterns, so that every version of AJV reads the schema the same way.
FORMAT_PATTERNS = {
    "email": r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    "uuid": r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$",
    "date": r"^[0-9]{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$",
    "date-time": r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}",
}
KIND_PATTERNS = {"lower": "[a-z]", "upper": "[A-Z]", "digit": "[0-9]", "special": r"[^A-Za-z0-9\s]", "letter": "[A-Za-z]"}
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
        if field["type"] == "number" and rule in ("below_min", "above_max") and "step" not in field:
            raise SpecError(f"rule '{rule}' needs 'step' on {field['path']}: the smallest difference that matters")
        step = 1 if field["type"] == "integer" else field.get("step", 0)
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


def wrong_types(field):
    if field["in"] == "body":
        return WRONG_TYPES[field["type"]]
    return WRONG_TEXT.get(field["type"], [])


def rule_value(field, change):
    """The value a rule gives for a field, and a short description of it."""
    rule = change.get("rule", "value")
    note = rule.replace("_", " ")
    if rule == "value":
        if "value" not in change:
            raise SpecError(f"the change to '{change['field']}' has no value")
        return change["value"], "= " + json.dumps(change["value"], ensure_ascii=False)
    if rule == "length":
        return text_of_length(field, change["length"]), f"{change['length']} characters"
    if rule in ("below_min", "at_min", "at_max", "above_max"):
        value = limit_value(field, rule)
        return value, note + (f" ({len(value)} characters)" if isinstance(value, str) else f" ({value})")
    if rule == "without":
        kinds = change["kinds"]
        unknown = [k for k in kinds if k not in CHARS and k != "letter"]
        if unknown:
            raise SpecError(f"unknown kind of character: {', '.join(unknown)}")
        length = max(field.get("min_length", 0), 8)
        return text_of_length(field, min(length, field.get("max_length", length)), kinds), "without " + ", ".join(kinds)
    if rule == "empty":
        return {"array": [], "object": {}}.get(field["type"], ""), note
    if rule == "blank":
        return " " * max(field.get("min_length", 0), 1), note
    if rule == "null":
        if field["in"] != "body":
            raise SpecError(f"{field['path']} is sent as text, so it can't be null")
        return None, note
    if rule == "wrong_type":
        options = dict(wrong_types(field))
        if change.get("type") not in options:
            raise SpecError(f"wrong_type for {field['path']} must be one of: {', '.join(options) or 'none'}")
        return copy.deepcopy(options[change["type"]]), f"sent as {change['type']}"
    if rule == "not_in_enum":
        if not field.get("enum"):
            raise SpecError(f"{field['path']} has no enum")
        return (max(field["enum"]) + 1 if field["type"] in ("integer", "number") else "NOT_IN_ENUM"), note
    if rule == "bad_format":
        if field.get("format") not in BAD_FORMATS:
            raise SpecError(f"give the badly formatted value for {field['path']}")
        return BAD_FORMATS[field["format"]], note
    raise SpecError(f"rule '{rule}' is not one of: {', '.join(RULES)}")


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


def get_at(root, path):
    node = root
    for step in steps_of(path):
        node = node[step]
    return node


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
    """Apply one change to the data. Returns its description."""
    rule = change.get("rule", "value")
    if rule == "extra_field":
        value = change.get("value", "unexpected")
        set_at(data["body"], change["field"], value)
        return f"{change['field']} extra field"
    field = find_field(request, change["field"])
    if rule == "missing":
        if field["in"] == "path":
            raise SpecError(f"{field['path']} is part of the address, so it can't be missing")
        try:
            remove_at(data["body"], field["path"]) if field["in"] == "body" else data[field["in"]].pop(field["path"])
        except (KeyError, IndexError, TypeError):
            raise SpecError(f"{field['path']} isn't in the valid data, so it can't be removed")
        return f"{field['path']} missing"
    value, note = rule_value(field, change)
    if field["in"] == "body":
        set_at(data["body"], field["path"], value)
    else:
        data[field["in"]][field["path"]] = value
    return f"{field['path']} {note}"


# --- request schema -----------------------------------------------------------------------------------------------

def request_schema(request):
    """JSON Schema of the body, from the rules stated for its fields."""
    root = {"type": "object", "properties": {}}
    body = [f for f in request["fields"] if f["in"] == "body"]
    for field in sorted(body, key=lambda f: len(steps_of(f["path"]))):
        node, steps = root, steps_of(field["path"])
        for step in steps:
            parent = node
            node = node.setdefault("items", {}) if isinstance(step, int) else \
                node.setdefault("properties", {}).setdefault(step, {})
        if field.get("required") and isinstance(steps[-1], str):
            parent.setdefault("required", []).append(steps[-1])
        node["type"] = [field["type"], "null"] if field.get("nullable") is True else field["type"]
        if field.get("enum"):
            node["enum"] = field["enum"] + ([None] if field.get("nullable") is True else [])
        for key, keyword in (("min_length", "minLength"), ("max_length", "maxLength"), ("minimum", "minimum"),
                             ("maximum", "maximum"), ("pattern", "pattern")):
            if key in field:
                node[keyword] = field[key]
        patterns = [KIND_PATTERNS[kind] for kind in field.get("needs", [])]
        if field.get("format") in FORMAT_PATTERNS:
            patterns.append(FORMAT_PATTERNS[field["format"]])
        if patterns:
            node["allOf"] = [{"pattern": pattern} for pattern in patterns]
    return root


def schema_problems(schema, value, where="data"):
    """Why a value doesn't match a schema made by request_schema. Empty when it matches."""
    kinds = schema.get("type", [])
    kinds = [kinds] if isinstance(kinds, str) else kinds
    if is_variable(value) and "string" not in kinds:
        return []  # filled in before sending, with a value of the right type
    right = {
        "string": isinstance(value, str), "null": value is None, "boolean": isinstance(value, bool),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "array": isinstance(value, list), "object": isinstance(value, dict)}
    if kinds and not any(right[kind] for kind in kinds):
        return [f"{where} is not of type {' or '.join(kinds)}"]
    found = []
    if "enum" in schema and value not in schema["enum"]:
        found.append(f"{where} is not an allowed value")
    if isinstance(value, str):
        found += [f"{where} is too short"] if len(value) < schema.get("minLength", 0) else []
        found += [f"{where} is too long"] if len(value) > schema.get("maxLength", len(value)) else []
        patterns = [schema["pattern"]] if "pattern" in schema else []
        patterns += [rule["pattern"] for rule in schema.get("allOf", [])]
        found += [f"{where} doesn't match {pattern}" for pattern in patterns if not re.search(pattern, value)]
    if right["number"]:
        found += [f"{where} is too small"] if value < schema.get("minimum", value) else []
        found += [f"{where} is too large"] if value > schema.get("maximum", value) else []
    if isinstance(value, dict):
        found += [f"{where}.{name} is missing" for name in schema.get("required", []) if name not in value]
        for name, part in schema.get("properties", {}).items():
            if name in value:
                found += schema_problems(part, value[name], f"{where}.{name}")
    if isinstance(value, list) and "items" in schema:
        for number, item in enumerate(value):
            found += schema_problems(schema["items"], item, f"{where}[{number}]")
    return found


def fill_variables(value, variables):
    """The value with each {{variable}} that has a value replaced by it, as Postman does before sending."""
    if isinstance(value, dict):
        return {key: fill_variables(item, variables) for key, item in value.items()}
    if isinstance(value, list):
        return [fill_variables(item, variables) for item in value]
    if isinstance(value, str) and not is_variable(value):
        return VARIABLE.sub(lambda m: str(variables.get(m.group(1), {}).get("value", "")), value)
    return value


def mark_raw(request, body):
    """Mark each {{variable}} in a field that isn't a string, so that it is sent without quotes."""
    body = copy.deepcopy(body)
    for field in request["fields"]:
        if field["in"] != "body" or field["type"] == "string":
            continue
        try:
            value = get_at(body, field["path"])
        except (KeyError, IndexError, TypeError):
            continue
        if is_variable(value):
            set_at(body, field["path"], f"@@raw:{value}@@")
    return body


# --- authentication and expected results --------------------------------------------------------------------------

def make_auth(auth):
    """The auth block. It names the environment variable that holds the token, never the token itself."""
    kind = auth.get("type")
    if kind not in AUTH_TYPES:
        raise SpecError(f"auth type '{kind}' is not one of: {', '.join(AUTH_TYPES)}")
    if set(auth) - AUTH_KEYS:
        raise SpecError(f"auth can hold only: {', '.join(sorted(AUTH_KEYS))}")
    if "token" in auth and auth["token"] != WRONG_TOKEN:
        raise SpecError(f"auth token can only be '{WRONG_TOKEN}'; name the environment variable of a real one")
    name = auth.get("token_env_var")
    if kind != "none" and "token" not in auth and not re.fullmatch(r"[A-Z][A-Z0-9_]*", name or ""):
        raise SpecError("auth needs token_env_var: the name of an environment variable, in capitals, digits and _")
    if kind == "api_key" and not auth.get("header_name"):
        raise SpecError("auth 'api_key' needs header_name, the header that carries the key")
    return {"type": kind, "token_env_var": name, **{k: auth[k] for k in ("header_name", "token") if k in auth}}


def make_expected(expected, data, request):
    """The expected result with every {"$sent": field} replaced by the value sent, or None when nothing is stated."""
    expected = expected or {}
    unknown = set(expected) - {*CHECKS, "source"}
    if unknown:
        raise SpecError(f"unknown expected result: {', '.join(sorted(unknown))}")
    if not any(expected.get(key) not in (None, {}, []) for key in CHECKS):
        return None
    if "status" in expected and (not isinstance(expected["status"], int) or isinstance(expected["status"], bool)):
        raise SpecError("expected status must be one whole number")
    if expected.get("outcome", "success") not in ("success", "refused"):
        raise SpecError("expected outcome must be success or refused")
    for kind in expected.get("body_types", {}).values():
        if kind not in TYPES:
            raise SpecError(f"body_types: '{kind}' is not a type")
    result = copy.deepcopy(expected)
    for path, value in result.get("body", {}).items():
        if isinstance(value, dict) and set(value) == {"$sent"}:
            field = find_field(request, value["$sent"])
            source = data[field["in"]]
            result["body"][path] = get_at(source, field["path"]) if field["in"] == "body" else source[field["path"]]
    return result


# --- the files ----------------------------------------------------------------------------------------------------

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
        where = f"request {request.get('id', '?')}"
        if not need(where, request, "id", "api_url", "base_path", "method", "path", "auth", "fields"):
            continue
        if request["id"].lower() in {i.lower() for i in ids}:
            errors.append(f"{where}: used twice")
        ids.add(request["id"])
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", request["id"]):
            errors.append(f"{where}: use only letters, digits, '.', '_' and '-'")
        if "envelope" in request and '"$payload"' not in json.dumps(request["envelope"]):
            errors.append(f"{where}: the envelope must hold \"$payload\" where the request data goes")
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
            for name in [case["request"]] + [row["request"] for row in case["data"] if "request" in row]:
                if name not in ids:
                    errors.append(f"{where}: request '{name}' doesn't exist")
            if not case["data"]:
                errors.append(f"{where}: has no data")
    listed = spec["document_case_ids"]
    errors += [f"case {i}: is in the test cases document but not in the spec" for i in listed if i not in seen]
    errors += [f"case {i}: is in the spec but not in the test cases document" for i in sorted(seen) if i not in listed]
    for request in spec["requests"]:
        if request.get("type_case") and request["type_case"] not in seen:
            errors.append(f"request {request.get('id')}: type_case '{request['type_case']}' doesn't exist")
    return errors


def build(spec):
    """Returns the data as {request id: content}, the mistakes, and the report."""
    errors = check_shape(spec)
    if errors:
        return None, errors, None
    requests = {r["id"]: r for r in spec["requests"]}
    rows = {name: [] for name in requests}
    counts, unstated, order = {}, [], 0

    def add_row(owner, case_id, request, title, changes, expected, auth=None, save=None, raw_body=None):
        nonlocal order
        order += 1
        counts[owner] = counts.get(owner, 0) + 1
        data_id = f"{owner}-D{counts[owner]:02d}"
        try:
            data = valid_data(request, order)
            notes = [apply_change(request, data, change) for change in changes]
            row = {"id": data_id, "test_case": case_id, "order": order, "title": title or "; ".join(notes),
                   "change": "; ".join(notes) or "valid data"}
            if auth:
                row["auth"] = make_auth(auth)
            for place, key in (("path", "path_values"), ("query", "query"), ("header", "headers")):
                if data[place]:
                    row[key] = data[place]
            if raw_body is not None:
                row["raw_body"] = raw_body
            else:
                row["data"] = data["body"]
            row["expected"] = make_expected(expected, data, request)
            if save:
                row["save"] = save
        except (SpecError, KeyError, TypeError, IndexError, AttributeError) as error:
            errors.append(f"{data_id}: {error if isinstance(error, SpecError) else f'{type(error).__name__}: {error}'}")
            return
        if row["expected"] is None:
            unstated.append(data_id)
        rows[request["id"]].append(row)

    skipped = []
    for case in spec["cases"]:
        if "not_run_reason" in case:
            skipped.append({"test_case": case["id"], "title": case["title"], "reason": case["not_run_reason"]})
            continue
        for row in case["data"]:
            add_row(case["id"], case["id"], requests[row.get("request", case["request"])],
                    case["title"] + (f" — {row['title']}" if row.get("title") else ""), row.get("changes", []),
                    row.get("expected", case.get("expected")), row.get("auth", case.get("auth")),
                    row.get("save", case.get("save")), row.get("raw_body"))

    type_rows, no_case = 0, []
    for request in spec["requests"]:
        if request.get("type_checks", True) is False:
            continue
        case_id, before = request.get("type_case"), order
        owner = case_id or f"{request['id']}-TYPE"
        for field in request["fields"]:
            if not field.get("include", True):
                continue
            where = f"{field['in']}:{field['path']}"
            checks = [({"field": where, "rule": "wrong_type", "type": kind}, f"{field['path']} sent as {kind}",
                       request.get("type_expected")) for kind, _ in wrong_types(field)]
            if field["in"] == "body" and field.get("nullable") is not True:
                # Null is only known to be wrong when the source says the field can't be null.
                known = request.get("type_expected") if field.get("nullable") is False else None
                checks.append(({"field": where, "rule": "null"}, f"{field['path']} sent as null", known))
            for change, title, expected in checks:
                add_row(owner, case_id, request, title, [change], expected)
        type_rows += order - before
        if order > before and not case_id:
            no_case.append(owner)

    variables = {"run_id": {"name": "run_id", "value": "1",
                            "description": "Part of every value that must be unique. Change it before each new run."}}
    for variable in spec.get("variables", []):
        if "name" not in variable:
            errors.append("variables: an entry has no name")
        elif variable.get("secret") and variable.get("value"):
            errors.append(f"variable {variable['name']}: is a secret, so its value must be left empty")
        else:
            variables[variable["name"]] = {"value": "", **variable}

    files, fill_in, no_service_key, no_url, env_vars = {}, set(), [], [], set()
    for name, request in requests.items():
        if not rows[name] and not errors:
            errors.append(f"request {name}: no test case uses it, so it has no data")
            continue
        try:
            auth = make_auth(request["auth"])
        except SpecError as error:
            errors.append(f"request {name}: {error}")
            continue
        content = {"api_url": request["api_url"], "base_path": request["base_path"], "auth": auth,
                   "method": request["method"], "path": request["path"]}
        content.update({k: request[k] for k in ("service", "service_status", "envelope", "headers") if k in request})
        content["request_schema"] = request_schema(request)
        content.update({k: request[k] for k in ("response_schema", "error_schema") if k in request})
        for row in rows[name]:
            if "raw_body" in row:
                try:
                    whole = envelope_schema(content.get("envelope", "$payload"), content["request_schema"])
                    sent = fill_variables(json.loads(row["raw_body"]), variables)
                    row["matches_request_schema"] = not schema_problems(whole, sent)
                except ValueError:
                    row["matches_request_schema"] = False
                continue
            problems = schema_problems(content["request_schema"], fill_variables(row["data"], variables))
            row["matches_request_schema"] = not problems
            if problems and row["change"] == "valid data":
                errors.append(f"{row['id']}: the valid data breaks the request schema: {'; '.join(problems)}")
        used = sorted(set(VARIABLE.findall(json.dumps([content, rows[name]], ensure_ascii=False))))
        for variable in used:
            if variable not in variables:
                errors.append(f"request {name}: variable {variable} is used but not listed in variables")
            elif variables[variable]["value"] == "":
                fill_in.add(variable)
        content["variables"] = [variables[v] for v in used if v in variables]
        content["cases"] = rows[name]
        files[name] = content
        if "service" in request and "envelope" not in request:
            no_service_key.append(name)
        if not request["api_url"]:
            no_url.append(name)
        env_vars |= {a["token_env_var"] for a in [auth] + [r["auth"] for r in rows[name] if "auth" in r]
                     if a["token_env_var"]}
    if not files and not errors:
        errors.append("there is nothing to run: no case has data")
    if errors:
        return None, errors, None
    return files, [], {
        "rows": order, "type_rows": type_rows, "counts": counts, "skipped": skipped, "unstated": unstated,
        "no_case": no_case, "no_service_key": no_service_key, "no_url": no_url, "fill_in": sorted(fill_in),
        "env_vars": sorted(env_vars)}


def main(source):
    try:
        with open(source, encoding="utf-8-sig") as file:
            spec = json.load(file)
    except (OSError, ValueError) as error:
        sys.exit(f"Can't read {source}: {error}")
    files, errors, report = build(spec)
    if errors:
        print(f"Nothing written. {len(errors)} problem(s) in {source}:")
        for error in errors:
            print(f"- {error}")
        sys.exit(1)
    folder = os.path.dirname(os.path.abspath(source))
    fields = {request["id"]: request for request in spec["requests"]}
    for name, content in files.items():
        for row in content["cases"]:
            if "data" in row:
                row["postman_data"] = mark_raw(fields[name], row["data"])
    collection_file = f"{os.path.basename(folder)}.postman_collection.json"
    with open(os.path.join(folder, collection_file), "w", encoding="utf-8", newline="\n") as file:
        json.dump(make_collection(spec["name"], spec.get("source", "not stated"), files), file, indent=1,
                  ensure_ascii=False)
        file.write("\n")
    written = {os.path.basename(source), collection_file}
    leftover = sorted(f for f in os.listdir(folder) if f.endswith(".json") and f not in written)

    print(f"Wrote {os.path.join(folder, collection_file)}")
    print(f"Requests described: {len(files)}")
    print(f"Data rows: {report['rows']} ({report['type_rows']} data type checks)")
    print("Rows per test case: " + ", ".join(f"{i}={n}" for i, n in report["counts"].items()))
    for title, lines in (
        ("Test cases with no data", [f"{s['test_case']} {s['title']}: {s['reason']}" for s in report["skipped"]]),
        ("Expected result not stated", report["unstated"]),
        ("Data type checks with no test case in the document", report["no_case"]),
        ("How the request names the service is not stated", report["no_service_key"]),
        ("api_url is empty", report["no_url"]),
        ("Variables to fill in before running", report["fill_in"]),
        ("Environment variables that must hold a token or key", report["env_vars"]),
        ("Older files in the folder, not written by this run", leftover),
    ):
        if lines:
            print(f"{title} ({len(lines)}):")
            for line in lines:
                print(f"- {line}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
