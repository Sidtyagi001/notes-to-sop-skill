#!/usr/bin/env python3
"""Validate a notes-to-sop draft. Read-only: never modifies input or SOP files."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

REQUIRED_HEADINGS = [
    "## 1. Purpose",
    "## 2. Scope",
    "## 3. Owners",
    "## 4. Procedure",
    "## 5. Checks",
    "## 6. Edge Cases",
    "## 7. Missing Information",
    "## 8. Sources",
]

PURPOSE = REQUIRED_HEADINGS[0]
SCOPE = REQUIRED_HEADINGS[1]
OWNERS = REQUIRED_HEADINGS[2]
PROCEDURE = REQUIRED_HEADINGS[3]
CHECKS = REQUIRED_HEADINGS[4]
EDGE_CASES = REQUIRED_HEADINGS[5]
MISSING = REQUIRED_HEADINGS[6]
SOURCES = REQUIRED_HEADINGS[7]

CITATION_RE = re.compile(r"\[([SM])(\d+)\]")
SEPARATOR_RE = re.compile(r"^:?-{3,}:?$")
NONE_MISSING_RE = re.compile(r"-\s+None identified from the provided notes\.")
SCOPE_RE = re.compile(r"^[-*]\s+\*\*(In scope|Out of scope):\*\*\s+(.+)$")
PLACEHOLDER_RE = re.compile(
    r"\b(?:TBD|TODO)\b|\[\s*(?:owner|role|name|date|time|insert[^\]]*)\s*\]|"
    r"<\s*(?:owner|role|name|date|time|insert[^>]*)\s*>|\?\?\?",
    re.IGNORECASE,
)


def _ids(text: str) -> Set[Tuple[str, int]]:
    return {(kind, int(number)) for kind, number in CITATION_RE.findall(text)}


def _clean_label(text: str) -> str:
    return re.sub(r"\s+", " ", CITATION_RE.sub("", text)).strip()


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _split_row(line: str) -> Optional[List[str]]:
    s = line.strip()
    if len(s) < 2 or not s.startswith("|") or not s.endswith("|"):
        return None
    inner = s[1:-1]
    cells: List[str] = []
    buffer: List[str] = []
    i = 0
    while i < len(inner):
        if inner[i] == "\\" and i + 1 < len(inner) and inner[i + 1] == "|":
            buffer.append("|")
            i += 2
        elif inner[i] == "|":
            cells.append("".join(buffer).strip())
            buffer = []
            i += 1
        else:
            buffer.append(inner[i])
            i += 1
    cells.append("".join(buffer).strip())
    return cells


def _parse_sections(text: str, errors: List[str]) -> Dict[str, str]:
    sections: Dict[str, str] = {}
    seen: List[str] = []
    current: Optional[str] = None
    buffer: List[str] = []

    def flush() -> None:
        if current in REQUIRED_HEADINGS:
            sections[current] = "\n".join(buffer)

    for lineno, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if stripped.startswith("## "):
            flush()
            buffer = []
            if stripped not in REQUIRED_HEADINGS:
                errors.append(
                    f"line {lineno}: unexpected section heading '{stripped}' "
                    "(use only the eight headings in the contract)"
                )
                current = None
            elif stripped in seen:
                errors.append(f"line {lineno}: duplicate section heading '{stripped}'")
                current = None
            else:
                current = stripped
                seen.append(current)
        elif current is not None:
            buffer.append(raw)
    flush()

    for heading in REQUIRED_HEADINGS:
        if heading not in sections:
            errors.append(f"missing required section heading: {heading}")
    present = [h for h in seen if h in sections]
    expected_order = [h for h in REQUIRED_HEADINGS if h in sections]
    if present != expected_order:
        errors.append(
            "section headings are out of order; expected: " + " -> ".join(REQUIRED_HEADINGS)
        )
    return sections


def _extract_table(
    body: str,
    section: str,
    headers: Sequence[str],
    errors: List[str],
) -> List[Dict[str, str]]:
    lines = body.splitlines()
    start: Optional[int] = None
    for i, line in enumerate(lines):
        if line.strip().startswith("|"):
            start = i
            break
    if start is None:
        errors.append(f"{section}: missing Markdown table")
        return []

    for line in lines[:start]:
        if line.strip():
            errors.append(f"{section}: unexpected text outside the table: {line.strip()[:60]!r}")
    end = start
    while end < len(lines) and lines[end].strip().startswith("|"):
        end += 1
    for line in lines[end:]:
        if line.strip():
            errors.append(f"{section}: unexpected text outside the table: {line.strip()[:60]!r}")

    block = lines[start:end]
    if len(block) < 2:
        errors.append(f"{section}: table needs a header row and a separator row")
        return []
    header = _split_row(block[0])
    separator = _split_row(block[1])
    if header != list(headers):
        errors.append(
            f"{section}: table columns must be {' | '.join(headers)}; got {' | '.join(header or [])}"
        )
        return []
    if (
        separator is None
        or len(separator) != len(headers)
        or not all(SEPARATOR_RE.fullmatch(cell) for cell in separator)
    ):
        errors.append(f"{section}: invalid table separator row")
        return []

    rows: List[Dict[str, str]] = []
    for offset, line in enumerate(block[2:], start=3):
        cells = _split_row(line)
        if cells is None or len(cells) != len(headers):
            found = "unparseable" if cells is None else str(len(cells))
            errors.append(f"{section}: table row {offset} has {found} cells; expected {len(headers)}")
            continue
        rows.append(dict(zip(headers, cells)))
    if not rows:
        errors.append(f"{section}: table must have at least one data row")
    return rows


def validate_sop(text: str, input_text: Optional[str] = None) -> List[str]:
    """Return a list of contract errors. An empty list means the SOP passes."""
    errors: List[str] = []
    if not text.strip():
        return ["document is empty"]

    nonblank = [line.strip() for line in text.splitlines() if line.strip()]
    title = nonblank[0]
    if not title.startswith("# ") or not re.search(r"\bSOP\b", title, re.IGNORECASE):
        errors.append("document must start with a level-1 SOP title, e.g. '# Vendor Invoice Intake SOP (Draft)'")
    elif "(draft)" not in title.lower():
        errors.append("title must mark the document as a draft, e.g. '# Vendor Invoice Intake SOP (Draft)'")

    lines = text.splitlines()
    first_section_index = next(
        (i for i, line in enumerate(lines) if line.strip().startswith("## ")),
        len(lines),
    )
    preamble = [line.strip() for line in lines[:first_section_index] if line.strip()]
    status_found = False
    for line in preamble[1:]:
        if (
            not status_found
            and line.startswith(">")
            and "draft for owner review" in line.lower()
        ):
            status_found = True
            continue
        errors.append(
            f"unexpected text between the title/status and the first section: {line[:80]!r}"
        )
    if not status_found:
        errors.append("missing blockquote status line containing 'Draft for owner review'")

    sections = _parse_sections(text, errors)
    owner_names: Dict[str, str] = {}
    defined_s: Set[int] = set()
    defined_m: Set[int] = set()

    # 1. Purpose
    if PURPOSE in sections:
        body = sections[PURPOSE].strip()
        if not body:
            errors.append(f"{PURPOSE}: section is empty")
        elif not _ids(body):
            errors.append(f"{PURPOSE}: must cite [S#] (or [M#] when purpose is not stated)")

    # 2. Scope
    if SCOPE in sections:
        body = sections[SCOPE]
        scope_seen: Set[str] = set()
        for line in body.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            match = SCOPE_RE.match(stripped)
            if not match:
                errors.append(
                    f"{SCOPE}: expected only '- **In scope:** ...' and '- **Out of scope:** ...' bullets"
                )
                continue
            label, detail = match.group(1), match.group(2).strip()
            if label in scope_seen:
                errors.append(f"{SCOPE}: duplicate '{label}' bullet")
            scope_seen.add(label)
            if not detail:
                errors.append(f"{SCOPE}: '{label}' bullet has no text")
            elif not _ids(detail):
                errors.append(f"{SCOPE}: '{label}' needs a [S#] or [M#] citation")
        for label in ("In scope", "Out of scope"):
            if label not in scope_seen:
                errors.append(f"{SCOPE}: missing '{label}' bullet")

    # 3. Owners
    owners_rows = (
        _extract_table(sections[OWNERS], OWNERS, ("Owner", "Responsibility", "Source"), errors)
        if OWNERS in sections
        else []
    )
    for row in owners_rows:
        owner, responsibility, source = row["Owner"], row["Responsibility"], row["Source"]
        if not (owner and responsibility and source):
            errors.append(f"{OWNERS}: every row needs Owner, Responsibility, and Source")
            continue
        clean = _clean_label(owner)
        if not clean:
            errors.append(f"{OWNERS}: owner cell has no label: {owner!r}")
            continue
        row_ids = _ids(owner) | _ids(responsibility) | _ids(source)
        source_ids = _ids(source)
        key = clean.casefold()
        if key == "unassigned":
            if not source_ids:
                errors.append(f"{OWNERS}: unassigned row for '{clean}' needs a citation in Source")
            if not any(kind == "M" for kind, _ in row_ids):
                errors.append(f"{OWNERS}: unassigned owner row needs an [M#] reference")
            owner_names["unassigned"] = "Unassigned"
        else:
            if not any(kind == "S" for kind, _ in source_ids):
                errors.append(f"{OWNERS}: known owner '{clean}' needs an [S#] citation in Source")
            if key in owner_names:
                errors.append(f"{OWNERS}: duplicate owner '{clean}'")
            else:
                owner_names[key] = clean

    # 4. Procedure
    procedure_rows = (
        _extract_table(sections[PROCEDURE], PROCEDURE, ("#", "Action", "Owner", "Source"), errors)
        if PROCEDURE in sections
        else []
    )
    step_numbers: Set[str] = set()
    for row in procedure_rows:
        number, action, owner, source = row["#"], row["Action"], row["Owner"], row["Source"]
        if not (number and action and owner and source):
            errors.append(f"{PROCEDURE}: every step needs #, Action, Owner, and Source")
            continue
        if not re.fullmatch(r"\d+", number):
            errors.append(f"{PROCEDURE}: step number '{number}' must be a whole number")
        elif number in step_numbers:
            errors.append(f"{PROCEDURE}: duplicate step number {number}")
        step_numbers.add(number)
        clean = _clean_label(owner)
        key = clean.casefold()
        if not clean:
            errors.append(f"{PROCEDURE}: step {number} has no owner label")
        elif key not in owner_names:
            errors.append(
                f"{PROCEDURE}: step {number} owner '{clean}' is not in the Owners table"
            )
        if key == "unassigned" and not any(kind == "M" for kind, _ in _ids(owner)):
            errors.append(f"{PROCEDURE}: step {number} uses Unassigned without a linked [M#]")
        source_ids = _ids(source)
        if not source_ids:
            errors.append(f"{PROCEDURE}: step {number} needs a citation in Source")
        elif not any(kind == "S" for kind, _ in source_ids):
            is_gap_row = (
                "no procedure steps specified" in action.casefold()
                and key == "unassigned"
                and any(kind == "M" for kind, _ in source_ids)
            )
            if not is_gap_row:
                errors.append(
                    f"{PROCEDURE}: step {number} needs an [S#] source; "
                    "use [M#] only for the 'No procedure steps specified' gap row"
                )

    # 5. Checks
    check_rows = (
        _extract_table(sections[CHECKS], CHECKS, ("ID", "Check", "Done by", "Source"), errors)
        if CHECKS in sections
        else []
    )
    check_ids: Set[str] = set()
    for row in check_rows:
        check_id, check, done_by, source = row["ID"], row["Check"], row["Done by"], row["Source"]
        if not (check_id and check and done_by and source):
            errors.append(f"{CHECKS}: every row needs ID, Check, Done by, and Source")
            continue
        if not re.fullmatch(r"C\d+", check_id):
            errors.append(f"{CHECKS}: check ID '{check_id}' must look like C1")
        elif check_id in check_ids:
            errors.append(f"{CHECKS}: duplicate check ID {check_id}")
        check_ids.add(check_id)
        clean = _clean_label(done_by)
        key = clean.casefold()
        source_ids = _ids(source)
        if not source_ids:
            errors.append(f"{CHECKS}: {check_id} needs a citation in Source")
        if not clean:
            errors.append(f"{CHECKS}: {check_id} has no 'Done by' label")
        elif key in owner_names:
            if key == "unassigned" and not any(kind == "M" for kind, _ in _ids(done_by)):
                errors.append(f"{CHECKS}: {check_id} uses Unassigned without a linked [M#]")
            if not any(kind == "S" for kind, _ in source_ids):
                errors.append(f"{CHECKS}: {check_id} has a known owner and needs an [S#] source")
        elif key.startswith("not specified") or key.startswith("unassigned"):
            if not any(kind == "M" for kind, _ in _ids(done_by)):
                errors.append(
                    f"{CHECKS}: {check_id} has no known performer; write 'Not specified [M#]'"
                )
        else:
            errors.append(
                f"{CHECKS}: {check_id} 'Done by' value '{clean}' is not in the Owners table "
                "and is not 'Not specified [M#]'"
            )

    # 6. Edge Cases
    edge_rows = (
        _extract_table(
            sections[EDGE_CASES], EDGE_CASES, ("ID", "Situation", "Handling", "Source"), errors
        )
        if EDGE_CASES in sections
        else []
    )
    edge_ids: Set[str] = set()
    for row in edge_rows:
        edge_id, situation, handling, source = (
            row["ID"],
            row["Situation"],
            row["Handling"],
            row["Source"],
        )
        if not (edge_id and situation and handling and source):
            errors.append(f"{EDGE_CASES}: every row needs ID, Situation, Handling, and Source")
            continue
        if not re.fullmatch(r"E\d+", edge_id):
            errors.append(f"{EDGE_CASES}: edge-case ID '{edge_id}' must look like E1")
        elif edge_id in edge_ids:
            errors.append(f"{EDGE_CASES}: duplicate edge-case ID {edge_id}")
        edge_ids.add(edge_id)
        if not _ids(source):
            errors.append(f"{EDGE_CASES}: {edge_id} needs a citation in Source")

    # 7. Missing Information
    missing_rows: List[Dict[str, str]] = []
    if MISSING in sections:
        body = sections[MISSING].strip()
        if NONE_MISSING_RE.fullmatch(body):
            missing_rows = []
        else:
            missing_rows = _extract_table(
                sections[MISSING],
                MISSING,
                ("ID", "Missing detail", "Why it matters", "Question to ask"),
                errors,
            )
            for row in missing_rows:
                missing_id = row["ID"]
                detail, why, question = (
                    row["Missing detail"],
                    row["Why it matters"],
                    row["Question to ask"],
                )
                if not (missing_id and detail and why and question):
                    errors.append(
                        f"{MISSING}: every row needs ID, Missing detail, Why it matters, and Question to ask"
                    )
                    continue
                if not re.fullmatch(r"M\d+", missing_id):
                    errors.append(f"{MISSING}: missing-information ID '{missing_id}' must look like M1")
                elif int(missing_id[1:]) in defined_m:
                    errors.append(f"{MISSING}: duplicate missing-information ID {missing_id}")
                else:
                    defined_m.add(int(missing_id[1:]))
                if not question.endswith("?"):
                    errors.append(f"{MISSING}: {missing_id} question must end with '?'")

    # 8. Sources
    source_rows = (
        _extract_table(sections[SOURCES], SOURCES, ("ID", "Exact input excerpt", "Location"), errors)
        if SOURCES in sections
        else []
    )
    normalized_input = _normalize(input_text) if input_text is not None else None
    for row in source_rows:
        source_id, excerpt, location = row["ID"], row["Exact input excerpt"], row["Location"]
        if not (source_id and excerpt and location):
            errors.append(f"{SOURCES}: every row needs ID, Exact input excerpt, and Location")
            continue
        if not re.fullmatch(r"S\d+", source_id):
            errors.append(f"{SOURCES}: source ID '{source_id}' must look like S1")
            continue
        number = int(source_id[1:])
        if number in defined_s:
            errors.append(f"{SOURCES}: duplicate source ID {source_id}")
            continue
        defined_s.add(number)
        if normalized_input is not None and _normalize(excerpt) not in normalized_input:
            snippet = excerpt if len(excerpt) <= 80 else excerpt[:77] + "..."
            errors.append(
                f"{SOURCES}: {source_id} excerpt is not verbatim in the input: {snippet!r}"
            )

    # Global citation resolution
    cited_s: Set[int] = set()
    cited_m: Set[int] = set()
    reference_text = "\n".join(
        body for heading, body in sections.items() if heading != SOURCES
    )
    for kind, number_text in CITATION_RE.findall(reference_text):
        number = int(number_text)
        if kind == "S":
            cited_s.add(number)
        else:
            cited_m.add(number)
    for number in sorted(cited_s - defined_s):
        errors.append(f"[S{number}] is cited but has no row in {SOURCES}")
    for number in sorted(cited_m - defined_m):
        errors.append(f"[M{number}] is cited but has no row in {MISSING}")
    for number in sorted(defined_s - cited_s):
        errors.append(f"Sources S{number} is listed but never cited in the SOP")

    # Bare placeholders are not allowed in sections 1-6 (Source excerpts are exempt).
    for heading in (PURPOSE, SCOPE, OWNERS, PROCEDURE, CHECKS, EDGE_CASES):
        if heading not in sections:
            continue
        for line in sections[heading].splitlines():
            match = PLACEHOLDER_RE.search(line)
            if match:
                errors.append(
                    f"{heading}: bare placeholder {match.group(0)!r} found; "
                    "use sourced text or 'Unassigned [M#]' / 'Not specified [M#]'"
                )

    return errors


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a notes-to-sop draft against the SKILL.md output contract."
    )
    parser.add_argument("sop", type=Path, help="path to the generated SOP Markdown file")
    parser.add_argument(
        "--input",
        dest="input_path",
        type=Path,
        help="path to the original notes or transcript; checks source excerpts are verbatim",
    )
    args = parser.parse_args(argv)

    try:
        text = _read_text(args.sop)
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: cannot read SOP file '{args.sop}': {exc}", file=sys.stderr)
        return 2

    input_text: Optional[str] = None
    if args.input_path is not None:
        try:
            input_text = _read_text(args.input_path)
        except (OSError, UnicodeError) as exc:
            print(f"ERROR: cannot read input file '{args.input_path}': {exc}", file=sys.stderr)
            return 2

    errors = validate_sop(text, input_text)
    if errors:
        print(f"INVALID: {args.sop} ({len(errors)} error(s))", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    suffix = " and source excerpts match the input" if input_text is not None else ""
    print(f"OK: {args.sop} satisfies the SOP draft contract{suffix}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
