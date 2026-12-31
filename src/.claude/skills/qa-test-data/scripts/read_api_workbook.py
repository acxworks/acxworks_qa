"""Read an API workbook (.xlsx) and print it as JSON. Needs only Python 3.

Usage:
    python read_api_workbook.py <workbook.xlsx>                      list the services, and the endpoints in full
    python read_api_workbook.py <workbook.xlsx> <service> [...]      every column of the named services

Cell text is printed exactly as it is in the workbook. Sheets without a Service column are always printed in full.
"""
import json
import posixpath
import re
import sys
import zipfile
from xml.etree import ElementTree

MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
LINK = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
INDEX_COLUMNS = ("Service", "Area", "Status")


def text_of(node):
    """All text of a cell or shared string, without phonetic hints."""
    parts = [t.text or "" for t in node.findall(f"{MAIN}t")]
    parts += [t.text or "" for run in node.findall(f"{MAIN}r") for t in run.findall(f"{MAIN}t")]
    return "".join(parts)


def cell_value(cell, shared):
    kind = cell.get("t")
    if kind == "inlineStr":
        inline = cell.find(f"{MAIN}is")
        return text_of(inline) if inline is not None else ""
    value = cell.findtext(f"{MAIN}v") or ""
    if kind == "s" and value:
        return shared[int(value)]
    return value


def read_sheets(path):
    """[(sheet name, [(row number, {column letters: text})])], in the workbook's order."""
    with zipfile.ZipFile(path) as book:
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            shared = [text_of(item) for item in ElementTree.fromstring(book.read("xl/sharedStrings.xml"))]
        links = {link.get("Id"): link.get("Target")
                 for link in ElementTree.fromstring(book.read("xl/_rels/workbook.xml.rels"))}
        sheets = []
        for sheet in ElementTree.fromstring(book.read("xl/workbook.xml")).iter(f"{MAIN}sheet"):
            target = links[sheet.get(LINK)]
            part = target.lstrip("/") if target.startswith("/") else posixpath.normpath(f"xl/{target}")
            rows = []
            for row in ElementTree.fromstring(book.read(part)).iter(f"{MAIN}row"):
                cells = {re.sub(r"\d", "", c.get("r")): cell_value(c, shared) for c in row.findall(f"{MAIN}c")}
                cells = {column: text for column, text in cells.items() if text.strip()}
                if cells:
                    rows.append((int(row.get("r")), cells))
            sheets.append((sheet.get("name"), rows))
        return sheets


def as_records(rows):
    """Rows under the header, as {header: text}. The header is the first row with at least three filled cells."""
    start = next((i for i, (_, cells) in enumerate(rows) if len(cells) >= 3), None)
    if start is None:
        return []
    header = {column: text.strip() for column, text in rows[start][1].items()}
    return [{"row": number, **{header.get(column, column): text for column, text in cells.items()}}
            for number, cells in rows[start + 1:]]


def main(path, wanted):
    try:
        sheets = [(name, as_records(rows)) for name, rows in read_sheets(path)]
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, ElementTree.ParseError) as error:
        sys.exit(f"Can't read {path}: {error}")
    known = {record["Service"] for _, records in sheets for record in records if "Service" in record}
    unknown = [name for name in wanted if name not in known]
    if unknown:
        sys.exit(f"Not in the workbook: {', '.join(unknown)}")
    result = {}
    for name, records in sheets:
        if any("Service" in record for record in records):
            if wanted:
                records = [record for record in records if record.get("Service") in wanted]
            else:
                records = [{key: record[key] for key in ("row", *INDEX_COLUMNS) if key in record} for record in records]
        result[name] = records
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])
