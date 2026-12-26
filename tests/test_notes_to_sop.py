"""Tests for the notes-to-sop skill, examples, and read-only validator."""

from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
EXAMPLES = ROOT / "examples"
VALIDATOR = SCRIPTS / "validate_sop.py"
GENERATOR = SCRIPTS / "generate_annotator_docx.py"
VENDOR_DIR = EXAMPLES / "01-vendor-invoice-intake"
VENDOR_PLAN = VENDOR_DIR / "annotator-guide-plan.json"
VENDOR_GUIDE = VENDOR_DIR / "annotator-guide.docx"

MINIMAL_SOURCE = "Alex does the thing [S9] [M99] and nothing else."
MINIMAL_NONE_SOP = f"""# Sample SOP (Draft)

> Draft for owner review. Built only from the provided source. `[S#]` = source excerpt; `[M#]` = missing detail.

## 1. Purpose
Do the thing. [S1]

## 2. Scope
- **In scope:** The thing. [S1]
- **Out of scope:** Other things. [S1]

## 3. Owners
| Owner | Responsibility | Source |
| --- | --- | --- |
| Alex | Does the thing. | [S1] |

## 4. Procedure
| # | Action | Owner | Source |
| --- | --- | --- | --- |
| 1 | Do the thing. | Alex | [S1] |

## 5. Checks
| ID | Check | Done by | Source |
| --- | --- | --- | --- |
| C1 | The thing is done. | Alex | [S1] |

## 6. Edge Cases
| ID | Situation | Handling | Source |
| --- | --- | --- | --- |
| E1 | Other things. | Not handled. | [S1] |

## 7. Missing Information
- None identified from the provided notes.

## 8. Sources
| ID | Exact input excerpt | Location |
| --- | --- | --- |
| S1 | {MINIMAL_SOURCE} | line 1 |
"""

GAP_ONLY_INPUT = "Nothing was decided at the meeting.\n"
GAP_ONLY_SOP = """# Undecided Process SOP (Draft)

> Draft for owner review. Built only from the provided source. `[S#]` = source excerpt; `[M#]` = missing detail.

## 1. Purpose
Purpose not specified in the provided notes [M1]; the notes state that nothing was decided [S1].

## 2. Scope
- **In scope:** Not specified [M2].
- **Out of scope:** Not specified [M3].

## 3. Owners
| Owner | Responsibility | Source |
| --- | --- | --- |
| Unassigned [M4] | Not specified [M4]. | [M4] |

## 4. Procedure
| # | Action | Owner | Source |
| --- | --- | --- | --- |
| 1 | No procedure steps specified in the source [M4]. | Unassigned [M4] | [M4] |

## 5. Checks
| ID | Check | Done by | Source |
| --- | --- | --- | --- |
| C1 | No checks specified in the source [M5]. | Not specified [M5] | [M5] |

## 6. Edge Cases
| ID | Situation | Handling | Source |
| --- | --- | --- | --- |
| E1 | No edge cases specified in the source [M6]. | Not specified [M6] | [M6] |

## 7. Missing Information
| ID | Missing detail | Why it matters | Question to ask |
| --- | --- | --- | --- |
| M1 | Process purpose | A reviewer cannot tell what the process is for. | What is the purpose of this process? |
| M2 | In-scope items | The process boundary is undefined. | What is in scope? |
| M3 | Out-of-scope items | The process boundary is undefined. | What is out of scope? |
| M4 | Procedure and owner | No steps or owner were stated. | What are the steps, and who owns them? |
| M5 | Checks | No checks were stated. | What checks should be performed? |
| M6 | Edge cases | No exceptions were stated. | Which edge cases should be handled? |

## 8. Sources
| ID | Exact input excerpt | Location |
| --- | --- | --- |
| S1 | Nothing was decided at the meeting. | line 1 |
"""

sys.path.insert(0, str(SCRIPTS))
import validate_sop  # noqa: E402  (import after adding scripts/ to sys.path)
import generate_annotator_docx as guide  # noqa: E402


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(VALIDATOR), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )


def run_generator(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(GENERATOR), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def load_vendor_plan() -> dict:
    return json.loads(VENDOR_PLAN.read_text(encoding="utf-8"))


def docx_parts(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def docx_text(path: Path) -> str:
    root = ET.fromstring(docx_parts(path)["word/document.xml"])
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paragraphs = []
    for para in root.findall(".//w:p", ns):
        paragraphs.append("".join(node.text or "" for node in para.findall(".//w:t", ns)))
    return "\n".join(paragraphs)


def example_paths(name: str) -> tuple[Path, Path]:
    folder = EXAMPLES / name
    return folder / "input.txt", folder / "expected-output.md"


def load_example(name: str) -> tuple[str, str]:
    input_path, output_path = example_paths(name)
    return (
        output_path.read_text(encoding="utf-8"),
        input_path.read_text(encoding="utf-8"),
    )


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestSkillAndExamples(unittest.TestCase):
    def test_skill_frontmatter_and_required_guidance(self) -> None:
        raw = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n", raw, re.DOTALL)
        self.assertIsNotNone(match, "SKILL.md must start with YAML frontmatter")
        frontmatter = match.group(1)
        self.assertRegex(frontmatter, r"(?m)^name: notes-to-sop$")
        description = re.search(r"(?m)^description: (.+)$", frontmatter)
        self.assertIsNotNone(description)
        self.assertLessEqual(len(description.group(1)), 1024)
        lowered = description.group(1).lower()
        for phrase in ("rough notes", "transcript", "sop", "never invents", "missing"):
            self.assertIn(phrase, lowered)

        for required in (
            "## Rules",
            "## Workflow",
            "## Output format",
            "## 1. Purpose",
            "## 3. Owners",
            "## 4. Procedure",
            "## 5. Checks",
            "## 6. Edge Cases",
            "## 7. Missing Information",
            "## 8. Sources",
            "Unassigned [M#]",
            "Not specified [M#]",
            "validate_sop.py",
            "Never overwrite the input",
        ):
            self.assertIn(required, raw)

    def test_exactly_three_examples_with_inputs_and_outputs(self) -> None:
        folders = sorted(p for p in EXAMPLES.iterdir() if p.is_dir())
        self.assertEqual(len(folders), 3)
        for folder in folders:
            self.assertTrue((folder / "input.txt").is_file(), folder.name)
            self.assertTrue((folder / "expected-output.md").is_file(), folder.name)

    def test_every_example_matches_contract_and_sources(self) -> None:
        for folder in sorted(p for p in EXAMPLES.iterdir() if p.is_dir()):
            with self.subTest(example=folder.name):
                output, source = load_example(folder.name)
                self.assertEqual(validate_sop.validate_sop(output, source), [])
                missing_rows = re.findall(r"(?m)^\|\s*M\d+\s*\|", output)
                self.assertGreaterEqual(len(missing_rows), 1)

    def test_examples_show_missing_owner_and_conflict(self) -> None:
        missing_owner, _ = load_example("02-refund-request")
        self.assertIn("Unassigned [M1]", missing_owner)
        self.assertIn("## 7. Missing Information", missing_owner)

        conflict, _ = load_example("03-launch-post")
        self.assertIn("unresolved between Legal and Finance", conflict)
        self.assertIn("Unassigned [M1]", conflict)
        self.assertIn("Not specified [M5]", conflict)


class TestValidatorRejections(unittest.TestCase):
    def setUp(self) -> None:
        self.good, self.source = load_example("01-vendor-invoice-intake")

    def assert_error(self, mutated: str, expected: str, *, use_input: bool = True) -> None:
        self.assertNotEqual(mutated, self.good, "mutation did not change the output")
        errors = validate_sop.validate_sop(mutated, self.source if use_input else None)
        self.assertTrue(
            any(expected in error for error in errors),
            f"expected {expected!r}; got {errors!r}",
        )

    def test_known_good_example_passes(self) -> None:
        self.assertEqual(validate_sop.validate_sop(self.good, self.source), [])
        self.assertEqual(validate_sop.validate_sop(self.good), [])

    def test_empty_document_is_rejected(self) -> None:
        self.assertEqual(validate_sop.validate_sop(""), ["document is empty"])

    def test_missing_required_section_is_rejected(self) -> None:
        mutated = re.sub(
            r"## 5\. Checks\n.*?(?=## 6\. Edge Cases)",
            "",
            self.good,
            count=1,
            flags=re.DOTALL,
        )
        self.assert_error(mutated, "missing required section heading: ## 5. Checks")

    def test_undefined_missing_reference_is_rejected(self) -> None:
        self.assert_error(self.good.replace("[M3]", "[M99]"), "[M99] is cited but has no row")

    def test_unknown_owner_in_procedure_is_rejected(self) -> None:
        mutated = self.good.replace(
            "check each invoice against its purchase order. | Priya | [S3] |",
            "check each invoice against its purchase order. | Finance | [S3] |",
        )
        self.assert_error(mutated, "owner 'Finance' is not in the Owners table")

    def test_non_verbatim_source_excerpt_is_rejected(self) -> None:
        mutated = self.good.replace(
            "Priya receives invoices in the shared AP inbox",
            "Priya receives invoices in the AP email inbox",
        )
        self.assert_error(mutated, "S3 excerpt is not verbatim in the input")

    def test_wrong_table_column_count_is_rejected(self) -> None:
        old_row = (
            "| C2 | Before payment is scheduled, confirm that Dev's approval is recorded in the AP tracker. "
            "| Not specified [M3] | [S9] |"
        )
        new_row = old_row[:-2] + " | extra |"
        mutated = self.good.replace(old_row, new_row)
        self.assert_error(mutated, "has 5 cells; expected 4")

    def test_question_must_end_with_question_mark(self) -> None:
        mutated = self.good.replace(
            "What should the team do if a vendor never responds to a correction request?",
            "What should the team do if a vendor never responds to a correction request.",
        )
        self.assert_error(mutated, "M1 question must end with '?'")

    def test_bare_placeholder_is_rejected(self) -> None:
        mutated = self.good.replace(
            "Ensure every vendor invoice has a matching purchase order before finance pays it. [S1]",
            "TBD [S1]",
        )
        self.assert_error(mutated, "bare placeholder 'TBD'")

    def test_unsourced_preamble_text_is_rejected(self) -> None:
        status = (
            "> Draft for owner review. Built only from the provided source. "
            "`[S#]` = source excerpt; `[M#]` = missing detail.\n"
        )
        mutated = self.good.replace(
            status, status + "\nAll refunds also require CEO approval.\n", 1
        )
        self.assert_error(mutated, "unexpected text between the title/status and the first section")

    def test_known_owner_needs_source_citation_in_source_cell(self) -> None:
        mutated = self.good.replace(
            "| Priya | Finance coordinator. Receives invoices",
            "| Priya [S3] | Finance coordinator. Receives invoices",
        ).replace(
            "schedules payment after approval. | [S3][S4][S5][S7] |",
            "schedules payment after approval. | source |",
        )
        self.assert_error(mutated, "known owner 'Priya' needs an [S#] citation in Source")

    def test_edge_case_needs_citation_in_source_cell(self) -> None:
        old_row = (
            "| E2 | The vendor never responds to the correction request. | "
            "Not specified [M1]; the notes state that no decision has been made [S10]. | [S10][M1] |"
        )
        mutated = self.good.replace(old_row, old_row.replace("| [S10][M1] |", "| none |"))
        self.assert_error(mutated, "E2 needs a citation in Source")

    def test_unused_source_is_rejected(self) -> None:
        mutated = self.good.replace("[S11]", "[S1]")
        self.assert_error(mutated, "Sources S11 is listed but never cited")

    def test_procedure_gap_row_cannot_have_a_known_owner(self) -> None:
        old_row = (
            "| 1 | Receive vendor invoices in the shared AP inbox and check each invoice against its purchase order. "
            "| Priya | [S3] |"
        )
        new_row = "| 1 | No procedure steps specified in the source [M3]. | Priya | [M3] |"
        mutated = self.good.replace(old_row, new_row)
        self.assert_error(mutated, "step 1 needs an [S#] source")

    def test_whitespace_normalized_excerpt_passes(self) -> None:
        mutated = self.good.replace(
            "| S1 | Goal: every vendor invoice must have a matching purchase order before finance pays it. | line 3 |",
            "| S1 | Goal:   every vendor invoice must have a matching purchase order before finance pays it. | line 3 |",
        )
        self.assertNotEqual(mutated, self.good)
        self.assertEqual(validate_sop.validate_sop(mutated, self.source), [])


class TestContractVariants(unittest.TestCase):
    def test_none_missing_form_passes_and_excerpt_brackets_are_not_citations(self) -> None:
        # The excerpt contains [S9] and [M99] as text. Those must not be resolved as citations.
        self.assertEqual(validate_sop.validate_sop(MINIMAL_NONE_SOP, MINIMAL_SOURCE + "\n"), [])
        self.assertEqual(validate_sop.validate_sop(MINIMAL_NONE_SOP), [])

    def test_none_missing_form_rejects_an_m_reference(self) -> None:
        mutated = MINIMAL_NONE_SOP.replace("Do the thing. [S1]", "Do the thing. [S1][M1]", 1)
        errors = validate_sop.validate_sop(mutated, MINIMAL_SOURCE + "\n")
        self.assertTrue(any("[M1] is cited but has no row" in error for error in errors), errors)

    def test_gap_rows_for_missing_sections_pass(self) -> None:
        self.assertEqual(validate_sop.validate_sop(GAP_ONLY_SOP, GAP_ONLY_INPUT), [])

    def test_escaped_pipe_in_excerpt_matches_input_pipe(self) -> None:
        input_text = "Alex does the thing [S9] [M99] | nothing else.\n"
        escaped_excerpt = r"Alex does the thing [S9] [M99] \| nothing else."
        sop = MINIMAL_NONE_SOP.replace(MINIMAL_SOURCE, escaped_excerpt)
        self.assertEqual(validate_sop.validate_sop(sop, input_text), [])


class TestCliAndReadOnlyBehaviour(unittest.TestCase):
    def test_cli_passes_a_valid_example(self) -> None:
        input_path, output_path = example_paths("01-vendor-invoice-intake")
        result = run_cli(str(output_path), "--input", str(input_path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK:", result.stdout)
        self.assertIn("source excerpts match the input", result.stdout)

    def test_cli_returns_1_for_invalid_sop(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bad = Path(temp) / "bad.md"
            bad.write_text("# Broken\n\nNot an SOP.\n", encoding="utf-8")
            result = run_cli(str(bad))
        self.assertEqual(result.returncode, 1)
        self.assertIn("INVALID:", result.stderr)
        self.assertIn("missing required section heading", result.stderr)

    def test_cli_returns_2_for_missing_sop_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "does-not-exist.md"
            result = run_cli(str(missing))
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR: cannot read SOP file", result.stderr)

    def test_cli_returns_2_for_missing_input_file(self) -> None:
        _, output_path = example_paths("01-vendor-invoice-intake")
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "does-not-exist.txt"
            result = run_cli(str(output_path), "--input", str(missing))
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR: cannot read input file", result.stderr)

    def test_cli_returns_2_for_non_utf8_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bad = Path(temp) / "bad-encoding.md"
            bad.write_bytes(b"\xff\xfe\x00not utf-8")
            result = run_cli(str(bad))
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR: cannot read SOP file", result.stderr)

    def test_validation_never_modifies_example_files(self) -> None:
        files = sorted(EXAMPLES.glob("*/*"))
        before = {path: sha256(path) for path in files}
        for folder in sorted(p for p in EXAMPLES.iterdir() if p.is_dir()):
            input_path, output_path = example_paths(folder.name)
            output, source = load_example(folder.name)
            self.assertEqual(validate_sop.validate_sop(output, source), [])
            result = run_cli(str(output_path), "--input", str(input_path))
            self.assertEqual(result.returncode, 0, result.stderr)
        after = {path: sha256(path) for path in files}
        self.assertEqual(before, after)


class TestAnnotatorGuidePlan(unittest.TestCase):
    def setUp(self) -> None:
        self.sop = guide.parse_sop((VENDOR_DIR / "expected-output.md").read_text(encoding="utf-8"))
        self.gap_ids = [row["ID"] for row in self.sop["gaps"]]
        self.plan = load_vendor_plan()

    def test_vendor_plan_passes_schema_and_covers_requested_material(self) -> None:
        self.assertEqual(guide.validate_plan(self.plan, self.gap_ids), [])
        self.assertEqual(self.gap_ids, ["M1", "M2", "M3"])
        self.assertEqual(
            [label["name"] for label in self.plan["labels"]],
            ["Vendor name", "Invoice number", "Amount", "PO match", "Approval recorded"],
        )
        type_names = [item["name"] for item in self.plan["annotation_types"]]
        self.assertEqual(type_names, ["Text span", "Single-label classification", "Verification"])
        self.assertEqual({row["id"] for row in self.plan["gap_guidance"]}, set(self.gap_ids))
        for label in self.plan["labels"]:
            self.assertEqual(label["status"], "proposed")
            self.assertIn(label["annotation_type"], type_names)
        self.assertEqual(self.plan["worked_sample"]["status"], "proposed")
        for item in self.plan["worked_sample"]["items"]:
            self.assertIn(item["span"], self.plan["worked_sample"]["text"])

    def test_plan_rejects_unknown_types_and_duplicate_names(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["labels"][0]["annotation_type"] = "Relationship"
        plan["labels"][1]["name"] = plan["labels"][0]["name"]
        plan["annotation_types"].append(copy.deepcopy(plan["annotation_types"][0]))
        joined = "\n".join(guide.validate_plan(plan, self.gap_ids))
        self.assertIn("labels[0].annotation_type: 'Relationship' is not defined in annotation_types", joined)
        self.assertIn("labels[1].name: duplicate label 'Vendor name'", joined)
        self.assertIn("annotation_types[3].name: duplicate annotation type 'Text span'", joined)

    def test_plan_rejects_bad_sample_spans_labels_types_and_gap_ids(self) -> None:
        plan = copy.deepcopy(self.plan)
        plan["worked_sample"]["items"][0]["span"] = "Northwind Office Supply"
        plan["worked_sample"]["items"][1]["label"] = "Vendor"
        plan["worked_sample"]["items"][2]["type"] = "Entity"
        plan["gap_guidance"][0]["id"] = "M99"
        plan["gap_guidance"].append(copy.deepcopy(plan["gap_guidance"][1]))
        joined = "\n".join(guide.validate_plan(plan, self.gap_ids))
        self.assertIn(
            "worked_sample.items[0].span: 'Northwind Office Supply' does not occur verbatim in worked_sample.text",
            joined,
        )
        self.assertIn("worked_sample.items[1].label: 'Vendor' is not defined in labels", joined)
        self.assertIn("worked_sample.items[2].type: 'Entity' is not defined in annotation_types", joined)
        self.assertIn(
            "gap_guidance[0].id: 'M99' is not a gap in the SOP's Missing Information section",
            joined,
        )
        self.assertIn("gap_guidance[3].id: duplicate guidance for M2", joined)

    def test_plan_rejects_wrong_schema_missing_fields_and_bad_status(self) -> None:
        self.assertEqual(guide.validate_plan([], self.gap_ids), ["plan: must be a JSON object"])
        plan = copy.deepcopy(self.plan)
        plan["schema_version"] = True
        del plan["follow_ups"]
        plan["labels"][0]["status"] = "approved"
        plan["worked_sample"]["items"] = []
        plan["guide"]["extra"] = "nope"
        joined = "\n".join(guide.validate_plan(plan, self.gap_ids))
        for expected in (
            "schema_version: must be 1",
            "plan: missing required field 'follow_ups'",
            "labels[0].status: must be 'proposed' or 'confirmed'",
            "worked_sample.items: must contain at least one item",
            "guide: unknown field 'extra'",
        ):
            self.assertIn(expected, joined)


class TestAnnotatorGuideCli(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.temp = Path(self._temp.name)
        self.sop = VENDOR_DIR / "expected-output.md"
        self.plan = VENDOR_PLAN
        self.input = VENDOR_DIR / "input.txt"
        self.out = self.temp / "annotator-guide.docx"

    def generate(self, *, out=None, sop=None, plan=None, input_file=None, sop_set=True):
        args = [
            str(sop or self.sop),
            str(plan or self.plan),
            "--out",
            str(out or self.out),
            "--input",
            str(input_file or self.input),
        ]
        if sop_set:
            args.append("--sop-set")
        return run_generator(*args)

    def test_generates_valid_docx_with_required_content(self) -> None:
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OK: wrote", result.stdout)
        self.assertIn("5 label(s), 3 open gap(s)", result.stdout)
        parts = docx_parts(self.out)
        for name in (
            "[Content_Types].xml",
            "_rels/.rels",
            "docProps/core.xml",
            "docProps/app.xml",
            "word/document.xml",
            "word/styles.xml",
            "word/footer1.xml",
            "word/_rels/document.xml.rels",
        ):
            self.assertIn(name, parts)
            ET.fromstring(parts[name])
        with zipfile.ZipFile(self.out) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(archive.read("word/document.xml").count(b"<w:tbl>"), archive.read("word/document.xml").count(b"</w:tbl>"))
        text = docx_text(self.out)
        for expected in (
            "Vendor Invoice Intake — Annotator Guide",
            "1. SOP summary at a glance",
            "Ensure every vendor invoice has a matching purchase order before finance pays it. [S1]",
            "2. Labels to annotate",
            "Vendor name",
            "Invoice number",
            "Amount",
            "PO match",
            "Approval recorded",
            "Proposed",
            "Text span",
            "Single-label classification",
            "Verification",
            "3. Annotation types",
            "4. Fictional worked sample",
            "FICTIONAL SAMPLE — not a real invoice or approval record",
            "Northwind Office Supplies",
            "NW-2048",
            "USD 4,280.00",
            "5. Human annotator follow-up and escalation",
            "6. Unresolved SOP gaps",
            "M1",
            "M2",
            "M3",
            "What should the team do if a vendor never responds to a correction request?",
            "What deadline should apply for a vendor to send a corrected invoice?",
            "Who should confirm that Dev's approval is recorded before payment is scheduled?",
        ):
            self.assertIn(expected, text)

    def test_committed_sample_docx_matches_generator_output(self) -> None:
        self.assertTrue(VENDOR_GUIDE.is_file(), "bundled annotator-guide.docx is missing")
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        committed = docx_parts(VENDOR_GUIDE)
        fresh = docx_parts(self.out)
        self.assertEqual(set(committed), set(fresh))
        for name in sorted(committed):
            if name == "docProps/core.xml":
                continue
            self.assertEqual(
                committed[name],
                fresh[name],
                f"{name} differs from the committed sample; regenerate annotator-guide.docx",
            )

    def test_generation_requires_sop_set_gate(self) -> None:
        result = self.generate(sop_set=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("not marked as set", result.stderr)
        self.assertIn("--sop-set", result.stderr)
        self.assertFalse(self.out.exists())

    def test_generator_rejects_invalid_sop_and_writes_nothing(self) -> None:
        bad = self.temp / "bad-sop.md"
        bad.write_text(self.sop.read_text(encoding="utf-8").replace("[M3]", "[M99]"), encoding="utf-8")
        result = self.generate(sop=bad)
        self.assertEqual(result.returncode, 1)
        self.assertIn("INVALID SOP:", result.stderr)
        self.assertIn("[M99] is cited but has no row", result.stderr)
        self.assertFalse(self.out.exists())

    def test_generator_verifies_source_excerpts_against_input(self) -> None:
        original = self.sop.read_text(encoding="utf-8")
        mutated = original.replace(
            "Priya emails the vendor to ask for a corrected invoice.",
            "Priya contacts the vendor to ask for a corrected invoice.",
        )
        self.assertNotEqual(original, mutated)
        self.assertEqual(validate_sop.validate_sop(mutated), [])
        bad = self.temp / "paraphrased-sop.md"
        bad.write_text(mutated, encoding="utf-8")
        result = self.generate(sop=bad)
        self.assertEqual(result.returncode, 1)
        self.assertIn("INVALID SOP:", result.stderr)
        self.assertIn("S5 excerpt is not verbatim in the input", result.stderr)
        self.assertFalse(self.out.exists())

    def test_generator_rejects_invalid_plan(self) -> None:
        plan = load_vendor_plan()
        plan["worked_sample"]["items"][0]["span"] = "Northwind Office Supply"
        bad_plan = self.temp / "bad-plan.json"
        bad_plan.write_text(json.dumps(plan), encoding="utf-8")
        result = self.generate(plan=bad_plan)
        self.assertEqual(result.returncode, 1)
        self.assertIn("INVALID PLAN:", result.stderr)
        self.assertIn("worked_sample.items[0].span", result.stderr)
        self.assertFalse(self.out.exists())

    def test_generator_refuses_to_overwrite_existing_output(self) -> None:
        self.out.write_bytes(b"keep this existing file")
        before = sha256(self.out)
        result = self.generate()
        self.assertEqual(result.returncode, 2)
        self.assertIn("already exists", result.stderr)
        self.assertIn("never overwritten", result.stderr)
        self.assertEqual(sha256(self.out), before)
        self.assertEqual(self.out.read_bytes(), b"keep this existing file")

    def test_generator_io_errors_exit_2_without_output(self) -> None:
        malformed = self.temp / "malformed.json"
        malformed.write_text("{not json", encoding="utf-8")
        result = self.generate(plan=malformed, out=self.temp / "a.docx")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not valid JSON", result.stderr)
        result = self.generate(plan=self.temp / "missing.json", out=self.temp / "b.docx")
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR: cannot read plan file", result.stderr)
        result = self.generate(sop=self.temp / "missing.md", out=self.temp / "c.docx")
        self.assertEqual(result.returncode, 2)
        self.assertIn("ERROR: cannot read SOP file", result.stderr)
        for name in ("a.docx", "b.docx", "c.docx"):
            self.assertFalse((self.temp / name).exists())

    def test_generator_handles_sop_with_no_missing_information(self) -> None:
        sop_path = self.temp / "minimal-sop.md"
        sop_path.write_text(MINIMAL_NONE_SOP, encoding="utf-8")
        input_path = self.temp / "minimal-input.txt"
        input_path.write_text(MINIMAL_SOURCE + "\n", encoding="utf-8")
        plan = load_vendor_plan()
        plan["guide"]["title"] = "Sample SOP — Annotator Guide"
        plan["gap_guidance"] = []
        plan_path = self.temp / "minimal-plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        result = self.generate(sop=sop_path, plan=plan_path, input_file=input_path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 open gap(s)", result.stdout)
        text = docx_text(self.out)
        self.assertIn("Sample SOP — Annotator Guide", text)
        self.assertIn("No open gaps were recorded in this SOP.", text)
        self.assertNotIn("Question to ask", text)

    def test_generator_renders_confirmed_labels_and_sample(self) -> None:
        plan = load_vendor_plan()
        plan["labels"][0]["status"] = "confirmed"
        plan["worked_sample"]["status"] = "confirmed"
        plan_path = self.temp / "confirmed-plan.json"
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        out = self.temp / "confirmed.docx"
        result = self.generate(plan=plan_path, out=out)
        self.assertEqual(result.returncode, 0, result.stderr)
        text = docx_text(out)
        self.assertIn("Vendor name\nConfirmed", text)
        self.assertIn("Invoice number\nProposed", text)
        self.assertIn("Confirmed SAMPLE", text)

    def test_generator_never_modifies_example_or_source_files(self) -> None:
        watched = sorted({self.sop, self.plan, self.input, VENDOR_GUIDE, *EXAMPLES.glob("*/*")})
        before = {path: sha256(path) for path in watched}
        result = self.generate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.out.exists())
        after = {path: sha256(path) for path in watched}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
