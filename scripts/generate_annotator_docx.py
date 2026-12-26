#!/usr/bin/env python3
"""Generate an annotator-guide DOCX from an owner-set SOP and an annotation plan.

Standard library only. Generation is gated on two conditions:

1. the SOP passes ``validate_sop.py`` (pass ``--input`` to verify every source
   excerpt against the original notes), and
2. the caller passes ``--sop-set`` to confirm the owner has marked the SOP as set.

The generator never modifies the SOP, the plan, or the input notes. The DOCX is
written once, to a new ``--out`` path; an existing file is never overwritten.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_sop  # noqa: E402  (local module next to this script)

SCHEMA_VERSION = 1
STATUSES = ("proposed", "confirmed")
STATUS_LABELS = {"proposed": "Proposed", "confirmed": "Confirmed"}

TOP_FIELDS = (
    "schema_version",
    "guide",
    "labels",
    "annotation_types",
    "worked_sample",
    "follow_ups",
    "gap_guidance",
)

# Page geometry (twips: 1/20 point). A4 portrait with 0.75" side margins.
PAGE_WIDTH = 11906
PAGE_HEIGHT = 16838
MARGIN_TOP = 1040
MARGIN_BOTTOM = 1020
MARGIN_LEFT = 1080
MARGIN_RIGHT = 1080
CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT  # 9746

# Palette (hex, no leading #).
BODY = "1E2A27"
MUTED = "5F716B"
TEAL = "0F766E"
TEAL_DARK = "0B4F4A"
DEEP = "0B3B3C"
DARK = "0B2E30"
LIGHT_TEAL = "EAF7F4"
TEAL_BORDER = "B9DDD6"
ROW_ALT = "F7FAF9"
BORDER = "D5E1DC"
WHITE = "FFFFFF"
AMBER = "8A5306"
AMBER_BG = "FFF5E0"
AMBER_BORDER = "EBCF99"
AMBER_ROW = "FFFCF5"
CODE_BG = "F2F7F6"
CODE_BORDER = "B7D3CD"

BODY_FONT = "Segoe UI"
MONO_FONT = "Consolas"


# ---------------------------------------------------------------------------
# SOP parsing and plan validation


def _s(mapping: Dict[str, Any], key: str) -> str:
    """Return a stripped string value (validation has already passed)."""
    return str(mapping[key]).strip()


def _status_of(item: Dict[str, Any]) -> str:
    return str(item.get("status", "proposed")).strip().lower()


def parse_sop(text: str) -> Dict[str, Any]:
    """Extract the display fields of a validated SOP. Validation must run first."""
    errors: List[str] = []
    sections = validate_sop._parse_sections(text, errors)
    title = next(
        (line.strip()[2:].strip() for line in text.splitlines() if line.strip().startswith("# ")),
        "SOP",
    )
    scope: Dict[str, str] = {}
    for line in sections.get(validate_sop.SCOPE, "").splitlines():
        match = validate_sop.SCOPE_RE.match(line.strip())
        if match:
            scope[match.group(1)] = match.group(2).strip()

    def rows(heading: str, headers: Sequence[str]) -> List[Dict[str, str]]:
        if heading not in sections:
            return []
        return validate_sop._extract_table(sections[heading], heading, headers, errors)

    owners = rows(validate_sop.OWNERS, ("Owner", "Responsibility", "Source"))
    procedure = rows(validate_sop.PROCEDURE, ("#", "Action", "Owner", "Source"))
    checks = rows(validate_sop.CHECKS, ("ID", "Check", "Done by", "Source"))
    edges = rows(validate_sop.EDGE_CASES, ("ID", "Situation", "Handling", "Source"))
    sources = rows(validate_sop.SOURCES, ("ID", "Exact input excerpt", "Location"))
    missing_body = sections.get(validate_sop.MISSING, "").strip()
    if validate_sop.NONE_MISSING_RE.fullmatch(missing_body):
        gaps: List[Dict[str, str]] = []
    else:
        gaps = rows(
            validate_sop.MISSING,
            ("ID", "Missing detail", "Why it matters", "Question to ask"),
        )
    if errors:
        raise ValueError("SOP structure could not be parsed after validation: " + "; ".join(errors))
    return {
        "title": title,
        "purpose": sections.get(validate_sop.PURPOSE, "").strip(),
        "in_scope": scope.get("In scope", ""),
        "out_of_scope": scope.get("Out of scope", ""),
        "owners": owners,
        "procedure": procedure,
        "checks": checks,
        "edges": edges,
        "gaps": gaps,
        "source_count": len(sources),
    }


def _check_object(
    errors: List[str],
    value: Any,
    path: str,
    required: Sequence[str],
    optional: Sequence[str] = (),
) -> bool:
    if not isinstance(value, dict):
        errors.append(f"{path}: must be an object")
        return False
    for key in value:
        if key not in required and key not in optional:
            errors.append(f"{path}: unknown field '{key}'")
    for key in required:
        if key not in value:
            errors.append(f"{path}: missing required field '{key}'")
    return True


def _text(errors: List[str], item: Dict[str, Any], key: str, path: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path}.{key}: must be a non-empty string")
        return ""
    return value.strip()


def _array(errors: List[str], item: Dict[str, Any], key: str, path: str, *, non_empty: bool) -> List[Any]:
    value = item.get(key)
    if not isinstance(value, list):
        errors.append(f"{path}: must be an array")
        return []
    if non_empty and not value:
        errors.append(f"{path}: must contain at least one item")
    return value


def _status(errors: List[str], item: Dict[str, Any], path: str) -> str:
    if "status" not in item:
        return "proposed"
    value = item["status"]
    if not isinstance(value, str) or value.strip().lower() not in STATUSES:
        errors.append(f"{path}.status: must be 'proposed' or 'confirmed'")
        return "proposed"
    return value.strip().lower()


def validate_plan(plan: Any, gap_ids: Sequence[str]) -> List[str]:
    """Validate an annotation plan. Returns itemized errors; [] means it is valid."""
    errors: List[str] = []
    if not isinstance(plan, dict):
        return ["plan: must be a JSON object"]
    for key in plan:
        if key not in TOP_FIELDS:
            errors.append(f"plan: unknown field '{key}'")
    for key in TOP_FIELDS:
        if key not in plan:
            errors.append(f"plan: missing required field '{key}'")
    version = plan.get("schema_version")
    if isinstance(version, bool) or version != SCHEMA_VERSION:
        errors.append(f"schema_version: must be {SCHEMA_VERSION}")

    # guide
    guide = plan.get("guide")
    if _check_object(errors, guide, "guide", ("title", "subtitle")):
        _text(errors, guide, "title", "guide")
        _text(errors, guide, "subtitle", "guide")

    # annotation types first, so labels can reference them
    type_names: Dict[str, str] = {}
    items = _array(errors, plan, "annotation_types", "annotation_types", non_empty=True)
    for index, item in enumerate(items):
        path = f"annotation_types[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path}: must be an object")
            continue
        _check_object(errors, item, path, ("name", "purpose", "when_to_use", "example", "follow_up"))
        name = _text(errors, item, "name", path)
        if name:
            key = name.casefold()
            if key in type_names:
                errors.append(f"{path}.name: duplicate annotation type '{name}'")
            else:
                type_names[key] = name
        for field in ("purpose", "when_to_use", "example", "follow_up"):
            _text(errors, item, field, path)

    # labels
    label_names: Dict[str, str] = {}
    items = _array(errors, plan, "labels", "labels", non_empty=True)
    for index, item in enumerate(items):
        path = f"labels[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path}: must be an object")
            continue
        _check_object(
            errors,
            item,
            path,
            ("name", "definition", "annotation_type", "example", "follow_up"),
            ("status",),
        )
        name = _text(errors, item, "name", path)
        if name:
            key = name.casefold()
            if key in label_names:
                errors.append(f"{path}.name: duplicate label '{name}'")
            else:
                label_names[key] = name
        for field in ("definition", "example", "follow_up"):
            _text(errors, item, field, path)
        _status(errors, item, path)
        type_name = _text(errors, item, "annotation_type", path)
        if type_name and type_name.casefold() not in type_names:
            errors.append(f"{path}.annotation_type: '{type_name}' is not defined in annotation_types")

    # worked sample
    sample = plan.get("worked_sample")
    if _check_object(
        errors,
        sample,
        "worked_sample",
        ("title", "text", "items"),
        ("status", "disclaimer"),
    ):
        _text(errors, sample, "title", "worked_sample")
        sample_text = _text(errors, sample, "text", "worked_sample")
        sample_status = _status(errors, sample, "worked_sample")
        if "disclaimer" in sample:
            _text(errors, sample, "disclaimer", "worked_sample")
        sample_items = _array(errors, sample, "items", "worked_sample.items", non_empty=True)
        for index, item in enumerate(sample_items):
            path = f"worked_sample.items[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{path}: must be an object")
                continue
            _check_object(errors, item, path, ("span", "label", "type", "note"))
            span = _text(errors, item, "span", path)
            label = _text(errors, item, "label", path)
            type_name = _text(errors, item, "type", path)
            _text(errors, item, "note", path)
            if span and sample_text and span not in sample_text:
                errors.append(f"{path}.span: {span!r} does not occur verbatim in worked_sample.text")
            if label and label.casefold() not in label_names:
                errors.append(f"{path}.label: '{label}' is not defined in labels")
            if type_name and type_name.casefold() not in type_names:
                errors.append(f"{path}.type: '{type_name}' is not defined in annotation_types")
        if sample_status not in STATUSES:
            errors.append("worked_sample.status: must be 'proposed' or 'confirmed'")

    # human follow-ups and escalation
    items = _array(errors, plan, "follow_ups", "follow_ups", non_empty=True)
    for index, item in enumerate(items):
        path = f"follow_ups[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path}: must be an object")
            continue
        _check_object(errors, item, path, ("topic", "when", "action", "escalate_to"))
        for field in ("topic", "when", "action", "escalate_to"):
            _text(errors, item, field, path)

    # gap guidance (optional entries, but every listed ID must exist in the SOP)
    known_gaps = {gap_id.casefold() for gap_id in gap_ids}
    seen_gaps: Dict[str, str] = {}
    guidance = _array(errors, plan, "gap_guidance", "gap_guidance", non_empty=False)
    for index, item in enumerate(guidance):
        path = f"gap_guidance[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path}: must be an object")
            continue
        _check_object(errors, item, path, ("id", "annotator_guidance", "proposed_route"))
        gap_id = _text(errors, item, "id", path)
        _text(errors, item, "annotator_guidance", path)
        _text(errors, item, "proposed_route", path)
        if gap_id:
            key = gap_id.casefold()
            if not re.fullmatch(r"M\d+", gap_id):
                errors.append(f"{path}.id: must look like M1")
            elif key not in known_gaps:
                errors.append(f"{path}.id: '{gap_id}' is not a gap in the SOP's Missing Information section")
            elif key in seen_gaps:
                errors.append(f"{path}.id: duplicate guidance for {gap_id}")
            else:
                seen_gaps[key] = gap_id
    return errors


# ---------------------------------------------------------------------------
# OOXML helpers (WordprocessingML, no third-party packages)

NS_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
XML_DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
GOLD = "C98A1B"

# A cell is a string or a list of paragraphs; each paragraph is a list of
# (text, run_options) tuples. Run options map to _run keyword arguments.
Run = Tuple[str, Dict[str, Any]]
Cell = Any


def _run(
    text: str,
    *,
    size: int = 20,
    bold: bool = False,
    italic: bool = False,
    color: str = BODY,
    font: str = BODY_FONT,
    caps: bool = False,
    char_spacing: int = 0,
    underline: bool = False,
) -> str:
    props = [f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>']
    if bold:
        props.append("<w:b/>")
    if italic:
        props.append("<w:i/>")
    if caps:
        props.append("<w:caps/>")
    props.append(f'<w:color w:val="{color}"/>')
    if char_spacing:
        props.append(f'<w:spacing w:val="{char_spacing}"/>')
    props.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    if underline:
        props.append('<w:u w:val="single"/>')
    pieces: List[str] = []
    for index, line in enumerate(str(text).split("\n")):
        if index:
            pieces.append("<w:br/>")
        pieces.append(f'<w:t xml:space="preserve">{escape(line)}</w:t>')
    return f'<w:r><w:rPr>{"".join(props)}</w:rPr>{"".join(pieces)}</w:r>'


def _para(
    runs: Any,
    *,
    style: Optional[str] = None,
    align: Optional[str] = None,
    before: int = 0,
    after: int = 100,
    line: Optional[int] = None,
    keep_next: bool = False,
    shading: Optional[str] = None,
) -> str:
    text = runs if isinstance(runs, str) else "".join(runs)
    props: List[str] = []
    if style:
        props.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        props.append("<w:keepNext/>")
    if shading:
        props.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shading}"/>')
    spacing = f'w:before="{before}" w:after="{after}"'
    if line is not None:
        spacing += f' w:line="{line}" w:lineRule="auto"'
    props.append(f"<w:spacing {spacing}/>")
    if align:
        props.append(f'<w:jc w:val="{align}"/>')
    return f'<w:p><w:pPr>{"".join(props)}</w:pPr>{text}</w:p>'


def _spacer(height: int = 110) -> str:
    return (
        '<w:p><w:pPr><w:spacing w:before="0" w:after="0" '
        f'w:line="{height}" w:lineRule="auto"/></w:pPr></w:p>'
    )


def _heading(text: str, level: int = 1) -> str:
    return _para(
        _run(text, size=30 if level == 1 else 23, bold=True, color=TEAL_DARK if level == 1 else DARK),
        style=f"Heading{level}",
    )


def _cell(
    content: Cell,
    width: int,
    *,
    fill: Optional[str] = None,
    size: int = 17,
    color: str = BODY,
    bold: bool = False,
    valign: str = "top",
    keep_next: bool = False,
) -> str:
    if isinstance(content, str):
        paragraphs: List[List[Run]] = [[(content, {})]]
    else:
        paragraphs = content
    pxml: List[str] = []
    for index, runs in enumerate(paragraphs):
        pieces: List[str] = []
        for text, options in runs:
            merged: Dict[str, Any] = {"size": size, "color": color, "bold": bold}
            merged.update(options)
            pieces.append(_run(str(text), **merged))
        after = 55 if index < len(paragraphs) - 1 else 0
        pxml.append(_para(pieces, after=after, line=250, keep_next=keep_next and index == len(paragraphs) - 1))
    shading = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else ""
    return (
        f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shading}'
        f'<w:vAlign w:val="{valign}"/></w:tcPr>{"".join(pxml)}</w:tc>'
    )


def _table(
    headers: Optional[Sequence[str]],
    rows: Sequence[Sequence[Cell]],
    widths: Sequence[int],
    *,
    header_fill: str = TEAL_DARK,
    header_color: str = WHITE,
    header_size: int = 16,
    size: int = 17,
    alt_fill: Optional[str] = ROW_ALT,
    row_fills: Optional[Sequence[Optional[str]]] = None,
    cell_fills: Optional[Sequence[Sequence[Optional[str]]]] = None,
    first_col_bold: bool = False,
    border_color: str = BORDER,
) -> str:
    if headers is not None and len(headers) != len(widths):
        raise ValueError("table headers and widths differ in length")
    total = sum(widths)
    edges = "".join(
        f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        for side in ("top", "left", "bottom", "right", "insideH", "insideV")
    )
    tbl_pr = (
        f'<w:tblPr><w:tblW w:w="{total}" w:type="dxa"/><w:tblBorders>{edges}</w:tblBorders>'
        '<w:tblLayout w:type="fixed"/><w:tblCellMar>'
        '<w:top w:w="70" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
        '<w:bottom w:w="70" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar>'
        '<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="0" '
        'w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
    )
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    out: List[str] = []
    if headers is not None:
        header_cells = "".join(
            _cell(title, width, fill=header_fill, size=header_size, color=header_color, bold=True, valign="center", keep_next=True)
            for title, width in zip(headers, widths)
        )
        out.append(f'<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>{header_cells}</w:tr>')
    for r_index, row in enumerate(rows):
        if len(row) != len(widths):
            raise ValueError(f"table row {r_index} has {len(row)} cells; expected {len(widths)}")
        base_fill = row_fills[r_index] if row_fills else (alt_fill if r_index % 2 else None)
        cells: List[str] = []
        for c_index, (value, width) in enumerate(zip(row, widths)):
            fill = base_fill
            if cell_fills:
                override = cell_fills[r_index][c_index]
                if override:
                    fill = override
            cells.append(_cell(value, width, fill=fill, size=size, bold=(first_col_bold and c_index == 0)))
        out.append(f'<w:tr><w:trPr><w:cantSplit/></w:trPr>{"".join(cells)}</w:tr>')
    return f'<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid>{"".join(out)}</w:tbl>'


def _box(paragraphs: Sequence[Sequence[Run]], *, fill: str, accent: str) -> str:
    """A single-cell callout with a thick left accent bar and no other borders."""
    no_border = '<w:{side} w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
    borders = (
        no_border.format(side="top")
        + f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{accent}"/>'
        + no_border.format(side="bottom")
        + no_border.format(side="right")
    )
    tbl_pr = (
        f'<w:tblPr><w:tblW w:w="{CONTENT_WIDTH}" w:type="dxa"/><w:tblBorders>{borders}</w:tblBorders>'
        '<w:tblLayout w:type="fixed"/><w:tblCellMar>'
        '<w:top w:w="140" w:type="dxa"/><w:left w:w="200" w:type="dxa"/>'
        '<w:bottom w:w="140" w:type="dxa"/><w:right w:w="180" w:type="dxa"/></w:tblCellMar>'
        '</w:tblPr>'
    )
    cell = _cell(paragraphs, CONTENT_WIDTH, fill=fill, size=18)
    grid = f'<w:gridCol w:w="{CONTENT_WIDTH}"/>'
    return f'<w:tbl>{tbl_pr}<w:tblGrid>{grid}</w:tblGrid><w:tr><w:trPr><w:cantSplit/></w:trPr>{cell}</w:tr></w:tbl>'


# ---------------------------------------------------------------------------
# Document content


def _status_tag(status: str) -> str:
    return STATUS_LABELS.get(status, "Proposed")


def _build_body(plan: Dict[str, Any], sop: Dict[str, Any]) -> List[str]:
    guide = plan["guide"]
    labels = plan["labels"]
    types = plan["annotation_types"]
    sample = plan["worked_sample"]
    follow_ups = plan["follow_ups"]
    guidance = {str(item["id"]).strip().casefold(): item for item in plan["gap_guidance"]}
    gaps = sop["gaps"]
    sample_status = _status_of(sample)

    body: List[str] = []

    # Title block
    body.append(_para(_run("ANNOTATOR GUIDE  ·  VALIDATED SOP  ·  OWNER-SET", size=15, bold=True, color=TEAL, char_spacing=24), after=70))
    body.append(_para(_run(_s(guide, "title"), size=40, bold=True, color=DARK), style="Title"))
    body.append(_para(_run(_s(guide, "subtitle"), size=21, color=MUTED), style="Subtitle"))

    meta_rows: List[List[Cell]] = [
        ["SOP", [[(_s(sop, "title"), {"bold": True, "size": 18, "color": DARK})]]],
        ["Generation gate", "The SOP passed validation and the owner marked it as set before this guide was generated."],
        [
            "Guide status",
            "Handoff draft for owner confirmation. Labels and sample items marked Proposed are not yet confirmed.",
        ],
    ]
    body.append(_table(None, meta_rows, [2200, CONTENT_WIDTH - 2200], first_col_bold=True, alt_fill=None,
                       cell_fills=[[LIGHT_TEAL, None]] * len(meta_rows)))
    body.append(_spacer(120))

    how_to = [
        [("How to use this guide", {"bold": True, "size": 21, "color": TEAL_DARK})],
    ]
    steps = (
        "Read the SOP summary (Section 1) so every label is tied to a source-cited rule in the set SOP.",
        "Use only the labels and annotation types in Sections 2 and 3. Proposed means the process owner has not confirmed it yet.",
        "Practice on the fictional worked sample (Section 4), then follow Section 5 when something is unclear, missing, or does not fit.",
        "If a case depends on an unresolved SOP gap, pause and use the Section 6 question. Never guess the answer inside an annotation.",
    )
    for number, text in enumerate(steps, start=1):
        how_to.append([(f"{number}.  ", {"bold": True, "color": TEAL_DARK}), (text, {})])
    body.append(_box(how_to, fill=LIGHT_TEAL, accent=TEAL))
    body.append(_spacer())

    # 1. SOP summary
    body.append(_heading("1. SOP summary at a glance"))
    body.append(_para(_run("A short reading aid for annotators. The validated SOP remains the source of truth.", size=19, color=MUTED)))
    stats = (
        (str(len(sop["procedure"])), "Procedure steps"),
        (str(len(sop["checks"])), "Checks"),
        (str(len(sop["edges"])), "Edge cases"),
        (str(len(gaps)), "Open SOP gaps"),
    )
    stat_row: List[Cell] = [
        [
            [(number, {"size": 36, "bold": True, "color": TEAL_DARK})],
            [(label, {"size": 13, "bold": True, "color": MUTED, "caps": True, "char_spacing": 10})],
        ]
        for number, label in stats
    ]
    body.append(_table(None, [stat_row], [2437, 2437, 2436, 2436], alt_fill=LIGHT_TEAL, border_color=WHITE))
    body.append(_spacer(140))

    owner_names = "; ".join(str(row["Owner"]).strip() for row in sop["owners"])
    snapshot = [
        ["Purpose", _s(sop, "purpose")],
        ["In scope", _s(sop, "in_scope")],
        ["Out of scope", _s(sop, "out_of_scope")],
        ["Owners named in the SOP", owner_names],
        ["Sources", f"{sop['source_count']} verbatim excerpt(s) listed in the validated SOP."],
    ]
    body.append(_table(None, snapshot, [2100, CONTENT_WIDTH - 2100], first_col_bold=True, alt_fill=None,
                       cell_fills=[[LIGHT_TEAL, None]] * len(snapshot)))
    body.append(_spacer())

    body.append(_heading("Procedure in the SOP", 2))
    body.append(_table(
        ("Step", "Action", "Owner"),
        [[str(row["#"]).strip(), row["Action"], row["Owner"]] for row in sop["procedure"]],
        [650, 7046, 2050],
    ))
    body.append(_spacer())

    body.append(_heading("Checks in the SOP", 2))
    body.append(_table(
        ("ID", "Check", "Done by", "Source"),
        [[row["ID"], row["Check"], row["Done by"], row["Source"]] for row in sop["checks"]],
        [600, 6096, 1500, 1550],
    ))
    body.append(_spacer())

    body.append(_heading("Edge cases in the SOP", 2))
    body.append(_table(
        ("ID", "Situation", "Handling", "Source"),
        [[row["ID"], row["Situation"], row["Handling"], row["Source"]] for row in sop["edges"]],
        [600, 3000, 4596, 1550],
    ))
    body.append(_spacer())
    body.append(_para(
        _run("Full wording and source excerpts remain in the validated SOP. This summary does not replace it.", size=17, italic=True, color=MUTED),
        after=60,
    ))

    # 2. Labels
    body.append(_heading("2. Labels to annotate"))
    body.append(_para(
        "Each label below was proposed from the validated SOP. Proposed means the owner has not confirmed the label, "
        "its type, or its example yet. Confirm them before annotating real documents."
    ))
    label_rows: List[List[Cell]] = []
    label_fills: List[List[Optional[str]]] = []
    for label in labels:
        status = _status_of(label)
        tag_color = AMBER if status == "proposed" else TEAL_DARK
        tag_fill = AMBER_ROW if status == "proposed" else LIGHT_TEAL
        label_rows.append([
            [
                [(_s(label, "name"), {"bold": True, "size": 18, "color": DARK})],
                [(_status_tag(status), {"bold": True, "size": 13, "color": tag_color, "caps": True, "char_spacing": 10})],
            ],
            _s(label, "annotation_type"),
            [[(f"“{_s(label, 'example')}”", {"italic": True})]],
            [
                [("What to annotate: ", {"bold": True, "color": TEAL_DARK}), (_s(label, "definition"), {})],
                [("Follow-up: ", {"bold": True, "color": AMBER}), (_s(label, "follow_up"), {})],
            ],
        ])
        label_fills.append([tag_fill, None, None, None])
    body.append(_table(
        ("Label & status", "Annotation type", "Sample example (fictional)", "What to annotate · annotator follow-up"),
        label_rows,
        [1680, 1400, 2950, 3716],
        cell_fills=label_fills,
    ))
    body.append(_spacer())
    body.append(_para(
        _run("Status key: ", size=17, bold=True, color=TEAL_DARK)
        + _run("Proposed", size=17, bold=True, color=AMBER)
        + _run(" = awaiting owner confirmation before use. ", size=17, color=MUTED)
        + _run("Confirmed", size=17, bold=True, color=TEAL_DARK)
        + _run(" = approved by the owner for annotation.", size=17, color=MUTED),
        after=60,
    ))

    # 3. Annotation types
    body.append(_heading("3. Annotation types"))
    body.append(_para("Use these types exactly as named. Every label in Section 2 maps to one of them."))
    type_rows: List[List[Cell]] = []
    for item in types:
        type_rows.append([
            [[(_s(item, "name"), {"bold": True, "color": DARK, "size": 18})]],
            _s(item, "purpose"),
            [
                [(_s(item, "when_to_use"), {})],
                [("Example: ", {"bold": True, "color": TEAL_DARK}), (_s(item, "example"), {"italic": True})],
            ],
            _s(item, "follow_up"),
        ])
    body.append(_table(
        ("Type", "Purpose", "When to use · example", "If unsure"),
        type_rows,
        [1500, 2500, 3100, 2646],
        first_col_bold=True,
    ))
    body.append(_spacer())

    # 4. Worked sample
    body.append(_heading("4. Fictional worked sample"))
    disclaimer = (
        _s(sample, "disclaimer")
        if "disclaimer" in sample
        else "Fictional sample data only. It is not a real vendor, invoice, purchase order, person, or approval record."
    )
    sample_note = (
        "Proposed calibration sample: confirm the spans, labels, value sets, and notes with the process owner before annotating real documents."
        if sample_status == "proposed"
        else "Confirmed by the owner for calibration. The content remains fictional sample data."
    )
    sample_box = [
        [(f"{_s(sample, 'title')}  ·  {STATUS_LABELS[sample_status]} SAMPLE", {"bold": True, "size": 20, "color": AMBER})],
        [(disclaimer, {})],
        [(sample_note, {"color": AMBER})],
    ]
    body.append(_box(sample_box, fill=AMBER_BG, accent=GOLD))
    body.append(_spacer(140))
    body.append(_box(
        [[(_s(sample, "text"), {"font": MONO_FONT, "size": 18, "color": DEEP})]],
        fill=CODE_BG,
        accent=CODE_BORDER,
    ))
    body.append(_spacer(140))
    body.append(_heading(f"{STATUS_LABELS[sample_status]} annotations on this sample", 2))
    item_rows: List[List[Cell]] = [
        [
            [[(f"“{_s(item, 'span')}”", {"bold": True, "color": TEAL_DARK})]],
            _s(item, "label"),
            _s(item, "type"),
            _s(item, "note"),
        ]
        for item in sample["items"]
    ]
    body.append(_table(
        ("Sample span", "Label", "Annotation type", "Annotator note"),
        item_rows,
        [2600, 1500, 1800, 3846],
        header_fill=AMBER if sample_status == "proposed" else TEAL_DARK,
        row_fills=[AMBER_ROW] * len(item_rows) if sample_status == "proposed" else None,
    ))
    body.append(_spacer())

    # 5. Follow-ups
    body.append(_heading("5. Human annotator follow-up and escalation"))
    body.append(_para(
        "The steps below are proposed guidance for the human annotator; they do not add rules to the SOP. "
        "Confirm every escalation route with the process owner before annotation starts."
    ))
    body.append(_table(
        ("Topic", "When it applies", "What the annotator does", "Proposed escalation route"),
        [
            [
                [[(_s(item, "topic"), {"bold": True, "color": DARK})]],
                _s(item, "when"),
                _s(item, "action"),
                _s(item, "escalate_to"),
            ]
            for item in follow_ups
        ],
        [1500, 2000, 3600, 2646],
    ))
    body.append(_spacer())

    # 6. Unresolved gaps
    body.append(_heading("6. Unresolved SOP gaps"))
    body.append(_para(
        "These questions remain open in the validated SOP (Section 7, Missing Information). Annotation must not "
        "answer them. When a case depends on one, pause the item, use the guidance below, and route the question "
        "to the process owner."
    ))
    if gaps:
        gap_rows: List[List[Cell]] = []
        gap_fills: List[List[Optional[str]]] = []
        for gap in gaps:
            gap_id = str(gap["ID"]).strip()
            note = guidance.get(gap_id.casefold())
            if note is None:
                follow = [
                    [("No annotator guidance provided yet. Do not decide the answer inside annotation; ask the process owner.", {})],
                    [("Proposed route: process owner — not named in the notes.", {"italic": True, "size": 16, "color": MUTED})],
                ]
            else:
                follow = [
                    [(_s(note, "annotator_guidance"), {})],
                    [(f"Proposed route: {_s(note, 'proposed_route')}", {"italic": True, "size": 16, "color": MUTED})],
                ]
            gap_rows.append([
                [[(gap_id, {"bold": True, "size": 19, "color": AMBER})]],
                gap["Missing detail"],
                gap["Question to ask"],
                follow,
            ])
            gap_fills.append([AMBER_ROW, None, None, None])
        body.append(_table(
            ("Gap", "Missing detail (from SOP)", "Question to ask", "Annotator follow-up · proposed route"),
            gap_rows,
            [650, 2650, 2900, 3546],
            header_fill=AMBER,
            cell_fills=gap_fills,
        ))
        body.append(_spacer())
    else:
        body.append(_box(
            [[("No open gaps were recorded in this SOP. If a case still does not fit the labels above, ask the process owner before annotating.", {})]],
            fill=LIGHT_TEAL,
            accent=TEAL,
        ))
        body.append(_spacer())

    closing = [
        [("What this guide is — and is not", {"bold": True, "size": 20, "color": TEAL_DARK})],
        [("It is a working aid derived from a validated, owner-set draft SOP. It does not approve the process, add policy, or replace the SOP.", {})],
        [("Before annotation starts, confirm every Proposed label, example, value set, and escalation route with the process owner. Fictional samples are for practice only.", {})],
    ]
    body.append(_box(closing, fill=LIGHT_TEAL, accent=TEAL))
    return body


# ---------------------------------------------------------------------------
# Package assembly


CONTENT_TYPES_XML = XML_DECL + (
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
    '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
    '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
    '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
    '</Types>'
)

ROOT_RELS_XML = XML_DECL + (
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
    '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
    '</Relationships>'
)

DOCUMENT_RELS_XML = XML_DECL + (
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    '</Relationships>'
)

APP_XML = XML_DECL + (
    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
    'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
    '<Application>notes-to-sop</Application><DocSecurity>0</DocSecurity><ScaleCrop>false</ScaleCrop>'
    '<LinksUpToDate>false</LinksUpToDate><SharedDoc>false</SharedDoc><HyperlinksChanged>false</HyperlinksChanged>'
    '<AppVersion>1.0</AppVersion></Properties>'
)


def _styles_xml() -> str:
    return XML_DECL + f"""<w:styles xmlns:w="{NS_W}">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{BODY_FONT}" w:hAnsi="{BODY_FONT}" w:cs="{BODY_FONT}"/><w:color w:val="{BODY}"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="110" w:line="270" w:lineRule="auto"/></w:pPr><w:rPr><w:rFonts w:ascii="{BODY_FONT}" w:hAnsi="{BODY_FONT}" w:cs="{BODY_FONT}"/><w:color w:val="{BODY}"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="0" w:after="80" w:line="270" w:lineRule="auto"/></w:pPr><w:rPr><w:b/><w:color w:val="{DARK}"/><w:sz w:val="40"/><w:szCs w:val="40"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="0" w:after="160" w:line="270" w:lineRule="auto"/></w:pPr><w:rPr><w:color w:val="{MUTED}"/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="5" w:color="{BORDER}"/></w:pBdr><w:spacing w:before="340" w:after="150" w:line="260" w:lineRule="auto"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="{TEAL_DARK}"/><w:sz w:val="30"/><w:szCs w:val="30"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="220" w:after="80" w:line="260" w:lineRule="auto"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="{DARK}"/><w:sz w:val="23"/><w:szCs w:val="23"/></w:rPr></w:style>
</w:styles>"""


def _footer_xml() -> str:
    rpr = (
        f'<w:rPr><w:rFonts w:ascii="{BODY_FONT}" w:hAnsi="{BODY_FONT}" w:cs="{BODY_FONT}"/>'
        f'<w:color w:val="{MUTED}"/><w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>'
    )

    def field(code: str) -> str:
        return (
            f'<w:r>{rpr}<w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r>{rpr}<w:instrText xml:space="preserve"> {code} </w:instrText></w:r>'
            f'<w:r>{rpr}<w:fldChar w:fldCharType="separate"/></w:r>'
            f'<w:r>{rpr}<w:t>1</w:t></w:r>'
            f'<w:r>{rpr}<w:fldChar w:fldCharType="end"/></w:r>'
        )

    return (
        XML_DECL
        + f'<w:ftr xmlns:w="{NS_W}"><w:p><w:pPr><w:pBdr><w:top w:val="single" w:sz="4" w:space="6" w:color="{BORDER}"/></w:pBdr>'
        '<w:spacing w:before="0" w:after="0"/><w:jc w:val="right"/></w:pPr>'
        f'<w:r>{rpr}<w:t xml:space="preserve">Annotator guide  ·  generated from a validated, owner-set SOP  ·  Page </w:t></w:r>'
        + field("PAGE")
        + f'<w:r>{rpr}<w:t xml:space="preserve"> of </w:t></w:r>'
        + field("NUMPAGES")
        + "</w:p></w:ftr>"
    )


def _core_xml(title: str, timestamp: str) -> str:
    return (
        XML_DECL
        + '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f"<dc:title>{escape(title)}</dc:title>"
        "<dc:subject>Annotator guide generated from a validated notes-to-sop draft</dc:subject>"
        "<dc:creator>notes-to-sop skill</dc:creator>"
        "<cp:keywords>notes-to-sop; annotator guide; SOP; annotation</cp:keywords>"
        "<dc:description>Proposed labels, annotation types, a fictional worked sample, human follow-up guidance, and unresolved SOP gaps.</dc:description>"
        "<cp:lastModifiedBy>notes-to-sop skill</cp:lastModifiedBy>"
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{timestamp}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{timestamp}</dcterms:modified>'
        "</cp:coreProperties>"
    )


def _utc_timestamp() -> str:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    moment: datetime
    if epoch:
        try:
            moment = datetime.fromtimestamp(int(epoch), tz=timezone.utc)
        except (ValueError, OverflowError, OSError):
            moment = datetime.now(timezone.utc)
    else:
        moment = datetime.now(timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_docx_bytes(plan: Dict[str, Any], sop: Dict[str, Any], *, timestamp: Optional[str] = None) -> bytes:
    """Return a complete DOCX package as bytes. Inputs must already be validated."""
    stamp = timestamp or _utc_timestamp()
    body = _build_body(plan, sop)
    body.append(_spacer(40))
    sect = (
        '<w:sectPr><w:footerReference w:type="default" r:id="rId1"/>'
        f'<w:pgSz w:w="{PAGE_WIDTH}" w:h="{PAGE_HEIGHT}"/>'
        f'<w:pgMar w:top="{MARGIN_TOP}" w:right="{MARGIN_RIGHT}" w:bottom="{MARGIN_BOTTOM}" w:left="{MARGIN_LEFT}" '
        'w:header="560" w:footer="480" w:gutter="0"/>'
        '<w:cols w:space="720"/><w:docGrid w:linePitch="360"/></w:sectPr>'
    )
    document = (
        XML_DECL
        + f'<w:document xmlns:w="{NS_W}" xmlns:r="{NS_R}"><w:body>'
        + "".join(body)
        + sect
        + "</w:body></w:document>"
    )
    title = _s(plan["guide"], "title")
    parts = (
        ("[Content_Types].xml", CONTENT_TYPES_XML),
        ("_rels/.rels", ROOT_RELS_XML),
        ("docProps/core.xml", _core_xml(title, stamp)),
        ("docProps/app.xml", APP_XML),
        ("word/document.xml", document),
        ("word/styles.xml", _styles_xml()),
        ("word/footer1.xml", _footer_xml()),
        ("word/_rels/document.xml.rels", DOCUMENT_RELS_XML),
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in parts:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            archive.writestr(info, text.encode("utf-8"))
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# Command line


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _write_new_file(path: Path, data: bytes) -> None:
    """Create path exclusively, never overwriting an existing file."""
    with open(path, "xb") as handle:
        try:
            handle.write(data)
        except BaseException:
            handle.close()
            try:
                path.unlink()
            except OSError:
                pass
            raise


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate an annotator-guide DOCX from a validated SOP and an annotation plan. "
            "Requires --sop-set, confirming the owner has marked the SOP as set."
        )
    )
    parser.add_argument("sop", type=Path, help="path to the validated SOP Markdown file")
    parser.add_argument("plan", type=Path, help="path to the annotation plan JSON file")
    parser.add_argument("--out", type=Path, required=True, help="new DOCX path to create; must not exist")
    parser.add_argument(
        "--input",
        dest="input_path",
        type=Path,
        help="path to the original notes or transcript; checks source excerpts verbatim",
    )
    parser.add_argument(
        "--sop-set",
        action="store_true",
        help="confirm the owner has marked the validated SOP as set; required before generation",
    )
    args = parser.parse_args(argv)

    if not args.sop_set:
        print(
            "ERROR: SOP is not marked as set. Rerun with --sop-set only after the owner confirms the SOP is set.",
            file=sys.stderr,
        )
        return 2

    try:
        sop_text = _read_text(args.sop)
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

    sop_errors = validate_sop.validate_sop(sop_text, input_text)
    if sop_errors:
        print(f"INVALID SOP: {args.sop} ({len(sop_errors)} error(s))", file=sys.stderr)
        for error in sop_errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    try:
        plan_raw = _read_text(args.plan)
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: cannot read plan file '{args.plan}': {exc}", file=sys.stderr)
        return 2
    try:
        plan = json.loads(plan_raw)
    except json.JSONDecodeError as exc:
        print(f"ERROR: plan file '{args.plan}' is not valid JSON: {exc}", file=sys.stderr)
        return 2

    sop = parse_sop(sop_text)
    gap_ids = [str(gap["ID"]).strip() for gap in sop["gaps"]]
    plan_errors = validate_plan(plan, gap_ids)
    if plan_errors:
        print(f"INVALID PLAN: {args.plan} ({len(plan_errors)} error(s))", file=sys.stderr)
        for error in plan_errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    if args.out.exists():
        print(
            f"ERROR: output file already exists: {args.out}. Choose a new --out path; existing files are never overwritten.",
            file=sys.stderr,
        )
        return 2

    try:
        data = build_docx_bytes(plan, sop)
    except Exception as exc:  # defensive: never leave a broken partial output behind
        print(f"ERROR: could not build the DOCX: {exc}", file=sys.stderr)
        return 2

    try:
        _write_new_file(args.out, data)
    except FileExistsError:
        print(
            f"ERROR: output file already exists: {args.out}. Choose a new --out path; existing files are never overwritten.",
            file=sys.stderr,
        )
        return 2
    except OSError as exc:
        print(f"ERROR: cannot write output file '{args.out}': {exc}", file=sys.stderr)
        return 2

    print(
        f"OK: wrote {args.out} (annotator guide for '{sop['title']}'; "
        f"{len(plan['labels'])} label(s), {len(sop['gaps'])} open gap(s))."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
