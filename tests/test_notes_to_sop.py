"""Tests for the notes-to-sop skill, examples, and read-only validator."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
EXAMPLES = ROOT / "examples"
VALIDATOR = SCRIPTS / "validate_sop.py"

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


if __name__ == "__main__":
    unittest.main()
