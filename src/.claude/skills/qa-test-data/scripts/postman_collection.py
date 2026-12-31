"""Turn the generated test data into one Postman collection (v2.1). Used by generate_combinations.py.

Folders: app > service > "Test cases" and "Data type checks". Every request has two scripts:
- pre-request: AJV checks that the data matches the request schema, or breaks it when the row is meant to be invalid
- post-response: AJV checks the response against its schema, then the expected result is checked
"""
import json
import re
import uuid
from urllib.parse import quote

SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "acxworks-qa/qa-test-data/postman")
VARIABLE = re.compile(r"\{\{[^{}]+\}\}")


def js(value):
    return json.dumps(value, ensure_ascii=False)


def for_url(value):
    """Encode a value for the address, leaving {{variables}} as they are."""
    text = value if isinstance(value, str) else json.dumps(value)
    parts = re.split(r"(\{\{[^{}]+\}\})", text)
    return "".join(p if VARIABLE.fullmatch(p) else quote(p, safe="") for p in parts)


def in_envelope(envelope, payload):
    """The envelope with the request data in place of "$payload"."""
    if envelope == "$payload":
        return payload
    if isinstance(envelope, dict):
        return {key: in_envelope(value, payload) for key, value in envelope.items()}
    if isinstance(envelope, list):
        return [in_envelope(value, payload) for value in envelope]
    return envelope


def envelope_schema(envelope, schema):
    """The request schema, wrapped in what the envelope adds around it."""
    if envelope == "$payload":
        return schema
    if isinstance(envelope, dict):
        return {"type": "object", "required": list(envelope),
                "properties": {key: envelope_schema(value, schema) for key, value in envelope.items()}}
    if isinstance(envelope, list):
        return {"type": "array"}
    return {"enum": [envelope]}


def has_body(content):
    return "envelope" in content or bool(content["request_schema"]["properties"])


def pre_request(content, row):
    schema = envelope_schema(content.get("envelope", "$payload"), content["request_schema"])
    matches = row["matches_request_schema"]
    name = "AJV: the request data matches the request schema" if matches else \
        "AJV: the request data breaks the request schema on purpose"
    return [
        "// Before sending: check the request data with AJV",
        "const Ajv = require('ajv');",
        f"const schema = {js(schema)};",
        "let matches = false;",
        "let reason = 'the body is not valid JSON';",
        "try {",
        "    const body = JSON.parse(pm.variables.replaceIn(pm.request.body.raw));",
        "    const validate = new Ajv({ allErrors: true }).compile(schema);",
        "    matches = validate(body);",
        "    reason = JSON.stringify(validate.errors);",
        "} catch (error) {",
        "    if (!(error instanceof SyntaxError)) { throw error; }",
        "}",
        f"pm.test({js(name)}, function () {{",
        f"    pm.expect(matches, reason).to.eql({js(matches)});",
        "});",
    ]


def post_response(content, row):
    wrapped = "envelope" in content
    lines = [
        "// After the response: check it with AJV, then check the expected result",
        "const Ajv = require('ajv');",
        "let reply = null;",
        "try { reply = pm.response.json(); } catch (error) { reply = null; }",
    ]
    if wrapped:
        lines += [
            "const replyData = reply && reply.payload !== undefined ? reply.payload : reply;",
            "const status = reply && Number.isInteger(reply.statusCode) ? reply.statusCode : pm.response.code;",
            "const message = reply && typeof reply.statusMessage === 'string' ? reply.statusMessage : pm.response.text();",
        ]
    else:
        lines += ["const replyData = reply;", "const status = pm.response.code;", "const message = pm.response.text();"]
    error = content.get("error_schema") or {}
    lines += [
        f"const successSchema = {js(content.get('response_schema'))};",
        f"const errorSchema = {js(error.get('schema'))};",
        f"const isDocumentedError = {js(error.get('statuses', []))}.includes(status);",
        "const schema = status < 400 ? successSchema : (isDocumentedError ? errorSchema : null);",
        "if (schema) {",
        "    pm.test('AJV: the response matches the response schema', function () {",
        "        const validate = new Ajv({ allErrors: true }).compile(schema);",
        "        const matches = validate(status < 400 ? replyData : reply);",
        "        pm.expect(matches, JSON.stringify(validate.errors)).to.eql(true);",
        "    });",
        "} else {",
        "    pm.test.skip('AJV: no schema is stated for this response', function () {});",
        "}",
    ]

    def test(name, line):
        return [f"pm.test({js(name)}, function () {{", f"    {line}", "});"]

    expected = row["expected"]
    if expected is None:
        lines.append("pm.test.skip('Expected result not stated', function () {});")
        expected = {}
    if "status" in expected:
        lines += test(f"Status is {expected['status']}", f"pm.expect(status).to.eql({expected['status']});")
    if expected.get("outcome") == "success":
        lines += test("The request is accepted", "pm.expect(status, message).to.be.within(200, 299);")
    if expected.get("outcome") == "refused":
        lines += test("The request is refused", "pm.expect(status, message).to.be.within(400, 499);")
    if "message_contains" in expected:
        text = expected["message_contains"]
        lines += test(f"Message contains: {text}", f"pm.expect(message).to.include({js(text)});")
    for path, value in expected.get("body", {}).items():
        wanted = f"pm.variables.replaceIn({js(value)})" if isinstance(value, str) and VARIABLE.search(value) else js(value)
        lines += test(f"Body: {path} is {js(value)}", f"pm.expect(_.get(replyData, {js(path)})).to.eql({wanted});")
    for path, kind in expected.get("body_types", {}).items():
        check = f"pm.expect(Number.isInteger(_.get(replyData, {js(path)}))).to.eql(true);" if kind == "integer" \
            else f"pm.expect(_.get(replyData, {js(path)})).to.be.a({js(kind)});"
        lines += test(f"Body: {path} is of type {kind}", check)
    for path in expected.get("body_absent", []):
        lines += test(f"Body: {path} is absent", f"pm.expect(_.has(replyData, {js(path)})).to.eql(false);")
    for name, value in expected.get("headers", {}).items():
        lines += test(f"Header: {name} is {value}", f"pm.expect(pm.response.headers.get({js(name)})).to.eql({js(value)});")
    if "max_ms" in expected:
        lines += test(f"Response takes at most {expected['max_ms']} ms",
                      f"pm.expect(pm.response.responseTime).to.be.at.most({expected['max_ms']});")
    for name, path in row.get("save", {}).items():
        lines.append(f"if (status < 400 && _.has(replyData, {js(path)})) {{ "
                     f"pm.collectionVariables.set({js(name)}, _.get(replyData, {js(path)})); }}")
    return lines


def make_auth(auth):
    """(Postman auth block, extra headers). Tokens are read from Postman variables with the same names."""
    token = auth.get("token") or "{{" + (auth["token_env_var"] or "") + "}}"
    if auth["type"] == "bearer":
        return {"type": "bearer", "bearer": [{"key": "token", "value": token, "type": "string"}]}, {}
    if auth["type"] == "api_key":
        return {"type": "noauth"}, {auth["header_name"]: token}
    if auth["type"] == "basic":
        return {"type": "noauth"}, {"Authorization": f"Basic {token}"}
    return {"type": "noauth"}, {}


def body_text(content, payload):
    """JSON text of the body. A {{variable}} in a field that isn't a string is sent without quotes."""
    text = json.dumps(in_envelope(content.get("envelope", "$payload"), payload), indent=2, ensure_ascii=False)
    return re.sub(r'"@@raw:(\{\{[^{}]+\}\})@@"', r"\1", text)


def make_item(name, content, row, base):
    path = content["path"]
    for key, value in row.get("path_values", {}).items():
        path = path.replace("{" + key + "}", for_url(value))
    query = [{"key": key, "value": for_url(value)} for key, value in row.get("query", {}).items()]
    path = content["base_path"] + path
    url = {"raw": base + path + ("?" + "&".join(f"{q['key']}={q['value']}" for q in query) if query else ""),
           "host": [base], "path": path.strip("/").split("/")}
    if query:
        url["query"] = query
    auth, extra = make_auth(row.get("auth", content["auth"]))
    headers = {**content.get("headers", {}), **extra, **row.get("headers", {})}
    about = [f"Data: {row['change']}"]
    if (row["expected"] or {}).get("source"):
        about.append(f"Expected result from: {row['expected']['source']}")
    if content.get("service_status"):
        about.append(f"Service status: {content['service_status']}")
    request = {"method": content["method"], "auth": auth, "url": url, "description": "\n".join(about)}
    events = [("test", post_response(content, row))]
    if has_body(content) or "raw_body" in row:
        headers = {"Content-Type": "application/json", **headers}
        raw = row["raw_body"] if "raw_body" in row else body_text(content, row["postman_data"])
        request["body"] = {"mode": "raw", "raw": raw, "options": {"raw": {"language": "json"}}}
        events.insert(0, ("prerequest", pre_request(content, row)))
    request["header"] = [{"key": k, "value": v if isinstance(v, str) else json.dumps(v)} for k, v in headers.items()]
    return {
        "id": str(uuid.uuid5(NAMESPACE, f"{name}/{row['id']}")),
        "name": f"{row['id']} · {row['title']}",
        "event": [{"listen": kind, "script": {"type": "text/javascript", "exec": lines}} for kind, lines in events],
        "request": request,
        "response": [],
    }


def make_collection(name, source, files):
    """files: {request id: content}, where each row also has postman_data (data with raw markers)."""
    apps, urls, variables = {}, {}, {}
    for request_id, content in files.items():
        app, dot, service = request_id.partition(".")
        if not dot:
            app, service = "", request_id
        key = f"{app or 'api'}_url"
        if urls.setdefault(key, content["api_url"]) == content["api_url"]:
            base = "{{" + key + "}}"
        else:
            base = content["api_url"]
        groups = {}
        for row in content["cases"]:
            groups.setdefault("Test cases" if row["test_case"] else "Data type checks", []).append(
                make_item(name, content, row, base))
        folder = {"name": service, "item": [{"name": group, "item": items} for group, items in groups.items()]}
        apps.setdefault(app, []).append(folder)
        for variable in content["variables"]:
            variables[variable["name"]] = {"key": variable["name"], "value": str(variable["value"]), "type": "string",
                                           "description": variable.get("description", "")}
        for auth in [content["auth"]] + [row["auth"] for row in content["cases"] if "auth" in row]:
            if auth["token_env_var"]:
                variables[auth["token_env_var"]] = {
                    "key": auth["token_env_var"], "value": "", "type": "string",
                    "description": "Token or key. Set it in a Postman environment, not here, so that it isn't shared."}
    items = []
    for app, folders in apps.items():
        items += [{"name": app, "item": folders}] if app else folders
    address = {key: {"key": key, "value": url, "type": "string", "description": "Address under test"}
               for key, url in urls.items()}
    return {
        "info": {
            "_postman_id": str(uuid.uuid5(NAMESPACE, name)), "name": name, "schema": SCHEMA,
            "description": f"Test data from: {source}\n\nThe valid requests create, change and delete real records. "
                           "Check the *_url variables before running, and never run this against production."},
        "item": items,
        "variable": list({**address, **variables}.values()),
    }
