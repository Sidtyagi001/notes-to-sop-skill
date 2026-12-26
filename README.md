<div align="center">
  <a href="https://github.com/Sidtyagi001/notes-to-sop-skill">
    <img src="docs/banner.png" alt="notes-to-sop — turn rough notes and meeting transcripts into source-grounded SOPs with an AI agent skill" width="100%">
  </a>

  <h1>Notes to SOP Skill</h1>

  <p><strong>Turn rough notes, meeting minutes, or a transcript into a draft SOP that cites its sources — and flags what is missing instead of making it up.</strong></p>

  <p>
    <a href="#requirements"><img alt="Python 3.9 or newer" src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white"></a>
    <a href="#tests"><img alt="44 automated tests passing" src="https://img.shields.io/badge/Tests-44%20passing-2DA44E?style=for-the-badge"></a>
    <a href="#requirements"><img alt="Zero dependencies: Python standard library only" src="https://img.shields.io/badge/Dependencies-0-0F766E?style=for-the-badge"></a>
    <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-EFB700?style=for-the-badge"></a>
    <img alt="Agent Skill: notes-to-sop" src="https://img.shields.io/badge/Agent%20Skill-notes--to--sop-0D9488?style=for-the-badge">
  </p>

  <p>
    <a href="#preview">Preview</a> &nbsp;·&nbsp;
    <a href="#installation">Installation</a> &nbsp;·&nbsp;
    <a href="#usage">Usage</a> &nbsp;·&nbsp;
    <a href="#annotator-guide">Annotator guide</a> &nbsp;·&nbsp;
    <a href="#examples">Examples</a> &nbsp;·&nbsp;
    <a href="#validation">Validation</a> &nbsp;·&nbsp;
    <a href="#faq">FAQ</a> &nbsp;·&nbsp;
    <a href="#known-limits">Known limits</a>
  </p>
</div>

> **TL;DR:** `notes-to-sop` is a free, reusable AI agent skill that converts rough notes or a meeting transcript into a structured draft SOP: purpose, scope, owners, numbered steps, checks, edge cases, and an explicit missing-information list. Facts carry exact `[S#]` source citations; gaps and conflicts become `[M#]` open questions instead of invented details. Once the owner marks the validated SOP as set, the skill also generates a formatted Word annotator guide (`.docx`) with proposed labels, sample examples, annotation types, a fictional worked sample, and human follow-up guidance. The bundled Python validator, DOCX generator, and 44 tests use only the standard library.

## What is notes-to-sop?

**notes-to-sop is an open-source Agent Skill and SOP generator that turns unstructured notes into a review-ready standard operating procedure.** Give it rough notes, meeting minutes, or a transcript. It extracts only what the source supports, organizes that into a consistent SOP format, and turns every absent owner, rule, threshold, or unresolved disagreement into a missing-information item for a human to answer.

It is designed for people who need repeatable process documentation without losing the line between **what was actually said** and **what someone guessed**. The included `validate_sop.py` script checks the SOP's structure, owner references, citations, and quoted excerpts. It never edits the input notes and never writes to disk.

**The handoff continues once the SOP is set.** After the owner explicitly marks the validated SOP as set, the skill can produce a Word annotator guide from a JSON annotation plan. The guide proposes labels with sample examples, annotation types, a fictional worked sample, human follow-up and escalation guidance, and every unresolved `M#` gap. `generate_annotator_docx.py` builds the `.docx` with the Python standard library only, refuses to overwrite an existing file, and will not run without the owner-set flag (`--sop-set`).

| At a glance | |
| --- | --- |
| **Skill name** | `notes-to-sop` |
| **Input** | Plain-text or Markdown rough notes, meeting minutes, or a transcript |
| **Output** | Markdown draft SOP with purpose, scope, owners, procedure, checks, edge cases, missing information, and sources; after the owner marks it set, an annotator-guide `.docx` built from a JSON annotation plan |
| **Annotator guide (gated)** | Generated only when the validated SOP is marked set by its owner (`--sop-set`): labels with sample examples, annotation types, a fictional worked sample, human follow-ups, and unresolved `M#` gaps |
| **Why it is different** | Every SOP fact is cited; gaps are listed as open questions; tentative ideas and conflicts are never silently resolved; guides keep proposals and fictional examples clearly labeled |
| **Validator, generator, and tests** | Python 3.9+ · standard library only · 44 tests |
| **License** | MIT |

## Preview

[![notes-to-sop example preview: a launch-post meeting transcript with an unresolved conflict on the left, and a source-cited draft SOP with missing-information cards on the right](docs/screenshots/example-output.png)](docs/screenshots/example-output.png)

Rendered preview of the bundled `03-launch-post` sample. The transcript is deliberately messy: Legal and Finance both appear as possible approvers, a checklist idea is only tentative, and nobody defined what happens if the draft misses Thursday. The draft SOP keeps the approval gate, leaves the approver unassigned as `M1`, and turns the other gaps into open questions. All sample data is fictional.

## Quick answers

| Question | Short answer |
| --- | --- |
| **What does notes-to-sop do?** | It turns rough notes, meeting minutes, or a transcript into a structured draft SOP with sources and explicit gaps. |
| **Does it invent missing details?** | No. Missing owners, deadlines, thresholds, checks, and conflicts must be written as `[M#]` items with open questions. |
| **What does the SOP contain?** | Purpose, scope, owners, numbered procedure, checks, edge cases, missing information, and a verbatim source table. |
| **Does it make a Word document?** | Yes — once the SOP passes validation and its owner marks it set. A zero-dependency generator turns a JSON annotation plan into a formatted annotator-guide `.docx`. |
| **What is in the annotator guide?** | SOP summary, proposed labels with sample examples, annotation types, a fictional worked sample, human follow-up and escalation guidance, and every unresolved `M#` gap. |
| **Do I need an API key?** | No. The validator, DOCX generator, and tests are local Python with zero dependencies. You bring an AI assistant to run the `SKILL.md` workflow. |
| **Does it work with meeting transcripts?** | Yes — plain-text or Markdown transcripts, notes, and minutes are supported. Audio and PDF files must be converted to text first. |
| **Can it replace a human reviewer?** | No. The output is a draft. The validator checks the contract and quotes, not whether a citation fully proves a sentence. |
| **Is it free?** | Yes, under the MIT License. |

## Why use notes-to-sop?

- **No invented owners or rules.** If the notes never name who approves a refund, the SOP says `Unassigned [M#]` — not a plausible-sounding team name.
- **Traceable by construction.** Every factual line cites an exact excerpt `[S#]`, and the Sources table lists each excerpt verbatim with a location.
- **Conflicts stay visible.** When two people or two rules disagree, both positions are recorded and the point goes to Missing Information. The skill does not pick a winner.
- **Tentative ideas do not become policy.** "We should probably…" or "at some point" becomes an open question unless the notes clearly decide it.
- **A validator catches drift.** A zero-dependency Python script checks headings, tables, owner references, citations, placeholders, and quoted excerpts against the original input.
- **Useful output on day one.** The template covers purpose, scope, owners, steps, checks, edge cases, missing information, and sources — not just a wall of prose.
- **Works with a real agent or a pasted prompt.** Install it as an Agent Skill, or paste `SKILL.md` into a chat and attach the notes.
- **Annotation-ready handoff.** Once the owner sets the validated SOP, one command turns a structured annotation plan into a formatted `.docx` with labels, sample examples, annotation types, a worked sample, and follow-ups — while every unresolved gap stays visible.
- **Three worked examples included.** Vendor invoice intake, refund request, and launch-post planning show clear notes, sparse notes, and a conflicting transcript. The vendor invoice example also ships a full annotation plan and generated annotator guide.

## How it works

```text
Rough notes / meeting transcript
              │
              ▼
  Agent follows SKILL.md ──────► exact source excerpts [S1] … [Sn]
              │
              ├── stated facts ───► Purpose · Scope · Owners · Procedure · Checks · Edge cases
              └── gaps/conflicts ─► Missing Information [M1] … [Mn] + open questions
              │
              ▼
  validate_sop.py --input original.txt ──► OK or itemized errors
              │
              ▼
  Draft SOP for process-owner review
              │
              │  owner marks the validated SOP as set  (gate)
              ▼
  Annotation plan (JSON) ──► labels · types · fictional sample · follow-ups · gap guidance
              │
              ▼
  generate_annotator_docx.py --sop-set ──► annotator-guide.docx
```

1. **Read the input and assign sources.** Each note or speaker turn becomes a numbered source excerpt copied exactly.
2. **Separate facts from gaps.** The agent sorts statements into purpose, scope, owners, actions, checks, exceptions, and unresolved points.
3. **Draft the SOP.** The output uses fixed headings and tables so every SOP is easy to review and compare.
4. **Flag instead of guessing.** Anything absent or conflicting becomes an `M#` row with a practical consequence and an open question.
5. **Validate.** `validate_sop.py` checks the contract and, with `--input`, verifies every quoted excerpt against the original notes.
6. **Wait for the owner.** The SOP stays a draft until its owner explicitly marks it as set. Neither the agent's review nor a passing validator counts as that approval.
7. **Generate the annotator guide.** After both gates pass, the agent writes an annotation plan and runs `generate_annotator_docx.py --sop-set` to create a new `.docx` of labels, examples, annotation types, a fictional worked sample, human follow-ups, and the open gaps.

## Installation

<a id="requirements"></a>

### Requirements

- An AI assistant that can load an Agent Skill (`SKILL.md`), **or** any chat where you can paste the skill text manually
- **Python 3.9 or newer** for the validator, annotator-guide generator, and tests
- Git (optional, for cloning)
- No `pip install`, no packages, no Node.js, no API key required by this repository. The DOCX generator uses only the standard library (`zipfile` + OOXML), so `python-docx` and Microsoft Word are **not** required.

### 1. Clone the repository

```bash
git clone https://github.com/Sidtyagi001/notes-to-sop-skill.git
cd notes-to-sop-skill
```

Prefer a download? Use **Code → Download ZIP** on GitHub, extract it, and open a terminal in the `notes-to-sop-skill` folder.

### 2. Install as an Agent Skill

Copy the folder into your assistant's skills directory. Rename the destination folder to `notes-to-sop` if your assistant requires the folder name to match the frontmatter `name`. Keep `SKILL.md`, `scripts/`, and `examples/` together so the skill can call the validator.

**macOS / Linux**

```bash
cp -r notes-to-sop-skill "<your-agent-skills-directory>/notes-to-sop"
```

**Windows PowerShell**

```powershell
Copy-Item -Recurse notes-to-sop-skill "<your-agent-skills-directory>\notes-to-sop"
```

Skill directories differ by assistant and version. Use the skills location documented for your tool; the commands above work with any directory it supports.

### 3. Or use it without installing

Paste the contents of [`SKILL.md`](SKILL.md) into a chat, then attach or paste your notes. You lose automatic script invocation, but the drafting rules and output format still apply. You can still run the validator locally.

### 4. Verify the local tools

```bash
python scripts/validate_sop.py examples/01-vendor-invoice-intake/expected-output.md --input examples/01-vendor-invoice-intake/input.txt
python scripts/generate_annotator_docx.py examples/01-vendor-invoice-intake/expected-output.md examples/01-vendor-invoice-intake/annotator-guide-plan.json --out annotator-guide.docx --sop-set --input examples/01-vendor-invoice-intake/input.txt
python -m unittest discover -s tests -v
```

The first command should print `OK: ... satisfies the SOP draft contract and source excerpts match the input.` The second should print `OK: wrote annotator-guide.docx (annotator guide for 'Vendor Invoice Intake SOP (Draft)'; 5 label(s), 3 open gap(s)).` The third should end with `OK` after 44 tests. On systems where `python` is not Python 3, use `python3`. Pick a new `--out` name if `annotator-guide.docx` already exists — the generator never overwrites a file.

<a id="usage"></a>

## Usage

### 1. Turn notes into an SOP

Once the skill is installed, give your assistant the notes and ask for the SOP in plain language. Example prompt:

```text
Use the notes-to-sop skill to turn examples/03-launch-post/input.txt into a draft SOP.
Save it as launch-post.sop.md. Cite exact excerpts and list every gap as an open question.
Do not invent missing owners or rules.
```

The skill writes to a **new** file or returns the Markdown in chat; it never overwrites the input. For the bundled launch-post transcript, the draft correctly records Jon as the drafter/publisher, leaves the approver as `Unassigned [M1]`, and keeps the checklist idea out of the procedure as `M2`.

### 2. Validate the drafted SOP

```bash
python scripts/validate_sop.py launch-post.sop.md --input examples/03-launch-post/input.txt
```

`--input` is optional, but recommended: it verifies that every excerpt in the Sources table appears verbatim in the original input after whitespace normalization. Without it, the validator still checks structure, references, tables, and placeholders.

**Example success output**

```text
OK: launch-post.sop.md satisfies the SOP draft contract and source excerpts match the input.
```

On Windows the printed path uses backslashes. Errors go to standard error and are reported together:

```text
INVALID: launch-post.sop.md (2 error(s))
- [M5] is cited but has no row in ## 7. Missing Information
- ## 8. Sources: S3 excerpt is not verbatim in the input: '...'
```

Fix the generated SOP and rerun. Do not edit the original notes to make validation pass.

### 3. Once the owner marks the SOP as set, generate the annotator guide

The guide is gated. Do not ask for it while the SOP is still a draft: both `validate_sop.py` passing and an explicit "the SOP is set" from the process owner are required.

```text
The owner has marked the vendor invoice intake SOP as set. Review whether
examples/01-vendor-invoice-intake/annotator-guide-plan.json fits our process,
mark anything I have not confirmed as Proposed, and generate the annotator guide DOCX.
Keep every open M# gap unresolved and use fictional sample data only.
```

To generate the bundled vendor invoice guide directly:

```bash
python scripts/validate_sop.py examples/01-vendor-invoice-intake/expected-output.md --input examples/01-vendor-invoice-intake/input.txt
python scripts/generate_annotator_docx.py examples/01-vendor-invoice-intake/expected-output.md examples/01-vendor-invoice-intake/annotator-guide-plan.json --out vendor-annotator-guide.docx --sop-set --input examples/01-vendor-invoice-intake/input.txt
```

It prints:

```text
OK: wrote vendor-annotator-guide.docx (annotator guide for 'Vendor Invoice Intake SOP (Draft)'; 5 label(s), 3 open gap(s)).
```

- `--sop-set` is the owner gate. Without it the generator exits `2` and writes nothing.
- The generator re-runs SOP validation (including verbatim source checks when `--input` is given), validates every plan field, and only then builds the DOCX.
- `--out` must be a new path. An existing file is never overwritten.
- Label prose, sample examples, value sets, and escalation routes stay `Proposed` until the owner confirms them. Open `M#` gaps are reproduced with their questions and are never answered inside the guide.

See [Annotator guide (DOCX)](#annotator-guide) for the plan schema and a preview of the bundled guide.

### 4. Run the test suite

<a id="tests"></a>

```bash
python -m unittest discover -s tests -v
```

The suite runs 44 tests in roughly ten seconds. It covers the skill contract, all three examples, rejection paths, CLI exit codes, the annotation-plan schema, DOCX package and XML integrity, the committed sample guide staying in sync with the generator, the owner-set gate, overwrite refusal, and hash checks confirming validation and generation never modify example or source files.

## What is inside each SOP?

| Section | What it records |
| --- | --- |
| **1. Purpose** | Why the process exists, in one or two source-backed sentences. |
| **2. Scope** | What is in scope and what is out of scope. Missing boundaries are flagged, not guessed. |
| **3. Owners** | Named people or roles from the source, or `Unassigned [M#]` when responsibility exists but no owner is stated. |
| **4. Procedure** | Numbered actions with an owner from the Owners table and a source citation. |
| **5. Checks** | Checks stated in the source, or direct verification of a stated requirement, with a known performer or `Not specified [M#]`. |
| **6. Edge Cases** | Exceptions, branches, and stated situations — including gaps where handling was never defined. |
| **7. Missing Information** | Every material gap as an `M#` row: what is missing, why it matters, and an open question ending in `?`. |
| **8. Sources** | `S#` rows containing an exact excerpt from the input and a location such as `line 4` or `turn 2`. |

### How `[S#]` and `[M#]` work

| Marker | Meaning |
| --- | --- |
| `[S3]` | Cites source excerpt `S3` in the Sources table. Several citations can appear together: `[S3][S8]`. |
| `Unassigned [M1]` | The source states the responsibility, but no owner is named; `M1` explains the gap. |
| `Not specified [M3]` | A detail or performer is absent; `M3` asks the open question. |
| `M1` table row | Missing detail, why it matters, and a question for the process owner. |

The validator rejects defined sources that are never cited and `[M#]` or `[S#]` references that have no matching row. It also rejects bare placeholders such as `TBD`, `TODO`, `???`, `<owner>`, or `[name]` in the SOP body.

<a id="annotator-guide"></a>

## Annotator guide (DOCX)

The annotator guide is the second, gated output. It exists only once the SOP has passed the validator and its owner has explicitly marked it as set. The skill writes an annotation plan in JSON, then `scripts/generate_annotator_docx.py` validates that plan and converts it to a Word document using only Python's standard library.

[![Rendered preview of the generated annotator-guide DOCX: page 1 with the owner-set SOP summary and page 4 with the fictional worked sample and follow-up table](docs/screenshots/annotator-guide.png)](examples/01-vendor-invoice-intake/annotator-guide.docx)

Rendered pages from the bundled [`annotator-guide.docx`](examples/01-vendor-invoice-intake/annotator-guide.docx), generated from the vendor invoice example. Click the image to open the document. All names, invoice numbers, amounts, and tracker entries in the sample are fictional.

### What is inside the annotator guide?

| Part | What it records |
| --- | --- |
| **Gate and how-to** | The SOP title, confirmation that it passed validation and was owner-set, and instructions for the annotator. |
| **1. SOP summary** | Purpose, scope, named owners, procedure, checks, edge cases, counts, and source count, extracted from the validated SOP. |
| **2. Labels** | Each label with Proposed/Confirmed status, annotation type, a fictional sample example, what to annotate, and what to do when it is unclear. |
| **3. Annotation types** | Purpose, when to use, example, and follow-up for each type — `Text span`, `Single-label classification`, and `Verification` in the bundled sample. |
| **4. Fictional worked sample** | Clearly marked invented sample text, then each span with its label, annotation type, and annotator note. |
| **5. Human follow-ups** | When each situation applies, what the annotator does, and the proposed escalation route. |
| **6. Unresolved SOP gaps** | Every `M#` from the SOP with its missing detail, question to ask, annotator guidance, and proposed route — none is answered. |

### Annotation plan schema

The plan is a small JSON document (`schema_version: 1`):

| Field | Required | Purpose |
| --- | --- | --- |
| `guide` | yes | `title` and `subtitle` shown at the top of the DOCX. |
| `annotation_types` | yes | Non-empty list of `{name, purpose, when_to_use, example, follow_up}`. Names must be unique. |
| `labels` | yes | Non-empty list of `{name, definition, annotation_type, example, follow_up, status?}`. `annotation_type` must name a defined type; `status` is `proposed` (default) or `confirmed`. |
| `worked_sample` | yes | `{title, text, items, status?, disclaimer?}`. Each item is `{span, label, type, note}`; every `span` must occur verbatim in `text`. |
| `follow_ups` | yes | Non-empty list of `{topic, when, action, escalate_to}` for human annotators and escalation. |
| `gap_guidance` | yes (may be `[]`) | List of `{id, annotator_guidance, proposed_route}`; every `id` must be an `M#` from the SOP. Every SOP `M#` is printed even if it has no guidance row. |

The bundled plan is [`examples/01-vendor-invoice-intake/annotator-guide-plan.json`](examples/01-vendor-invoice-intake/annotator-guide-plan.json). It has five proposed labels — Vendor name, Invoice number, Amount, PO match, and Approval recorded — three annotation types, a fictional invoice sample, five human follow-up rows, and guidance for `M1`–`M3`.

### Generation gates and exit codes

`generate_annotator_docx.py SOP PLAN --out NEW.docx --sop-set [--input INPUT]`

| Exit code | Meaning |
| --- | --- |
| `0` | The guide was written to the new `--out` path. |
| `1` | The SOP or the annotation plan is invalid; every error is listed on standard error and nothing is written. |
| `2` | Usage error, missing `--sop-set` gate, unreadable or non-UTF-8 file, malformed JSON plan, or the output path already exists. Nothing is written or overwritten. |

- **Two gates before any output.** The generator runs `validate_sop.py` itself (including verbatim excerpt checks with `--input`) and requires `--sop-set`.
- **Proposals stay labeled.** Labels and worked samples are `Proposed` unless the plan marks them `confirmed`; the DOCX shows that status and calls out fictional sample data.
- **No invented answers.** Every open `M#` gap from the SOP appears with its original question; guidance tells the annotator to pause and route the question instead of answering it.
- **Zero dependencies.** The DOCX is assembled as OOXML with `zipfile` and `xml.sax.saxutils`; no `python-docx`, Word automation, or template file is required. A locally installed Word can open the output, and the test suite parses it both as a ZIP and with `ElementTree`.
- **No overwrites.** `--out` must be a new path and the file is created exclusively; the SOP, plan, input, and examples are never modified.

## Examples

All three examples use fictional sample data. Each folder contains an `input.txt` and an `expected-output.md`. The vendor invoice folder also contains the annotation plan [`annotator-guide-plan.json`](examples/01-vendor-invoice-intake/annotator-guide-plan.json) and the generated [`annotator-guide.docx`](examples/01-vendor-invoice-intake/annotator-guide.docx).

| Example | Input | Expected output | What it demonstrates |
| --- | --- | --- | --- |
| **Vendor invoice intake** | [`input.txt`](examples/01-vendor-invoice-intake/input.txt) | [`expected-output.md`](examples/01-vendor-invoice-intake/expected-output.md) | Relatively clear notes with named owners and explicit checks; the vendor non-response rule, correction deadline, and check performer become `M1`–`M3`. Also ships a five-label annotation plan and the generated annotator guide. |
| **Customer refund request** | [`input.txt`](examples/02-refund-request/input.txt) | [`expected-output.md`](examples/02-refund-request/expected-output.md) | Sparse notes with no named process owners and undecided approval rules; missing owners stay `Unassigned`, and no approver is invented. |
| **Launch post from a transcript** | [`input.txt`](examples/03-launch-post/input.txt) | [`expected-output.md`](examples/03-launch-post/expected-output.md) | A Legal-vs-Finance conflict is preserved as `M1`; a tentative checklist idea stays out of the steps as `M2`; the unnamed check performer is `M5`. |

Every expected output passes the validator with its matching `--input` file, and the bundled vendor guide regenerates byte-for-byte (apart from document timestamps) from its plan. The examples are inputs to the test suite, not scratch files: validation, generation, and tests never modify them.

## Validation

[![Example terminal output from notes-to-sop validation and tests: the validator prints OK and the unittest suite runs 44 tests with result OK](docs/screenshots/validation.png)](docs/screenshots/validation.png)

`scripts/validate_sop.py` is a read-only checker. It validates:

- a level-1 draft title and the `Draft for owner review` status line, with no unsourced text between the status and Section 1;
- all eight required sections, in order, with the exact table columns;
- one `In scope` and one `Out of scope` bullet, each with a citation;
- a citation in the `Source` column of every table row;
- owner references in Procedure and Checks that match the Owners table, unless explicitly marked missing with `[M#]`;
- `M#` references that resolve to rows in Missing Information, with questions ending in `?`;
- `S#` references that resolve to rows in Sources, and source rows that are actually cited; bracket tokens inside a quoted excerpt are treated as quote text, not citations;
- with `--input`, every source excerpt appears verbatim in the input after whitespace is normalized (wording and case still must match);
- no obvious bare placeholders (`TBD`, `TODO`, `???`, `<owner>`, `[name]`, and similar forms) in the SOP body.

It does **not** prove that a cited sentence semantically supports the claim it is attached to. That is the human reviewer's job.

| Exit code | Meaning |
| --- | --- |
| `0` | The SOP satisfies the contract; with `--input`, all source excerpts match. |
| `1` | The SOP is invalid; every detected error is listed. |
| `2` | Usage error, unreadable file, or non-UTF-8 file. |

`generate_annotator_docx.py` runs this validator before writing anything, then validates the annotation plan; see [Generation gates and exit codes](#annotator-guide). It does not change what the validator checks.

## FAQ

**Is notes-to-sop an SOP generator?**  
Yes. It is a reusable agent skill that guides an AI assistant to generate a draft standard operating procedure from rough notes, minutes, or a transcript, using a fixed eight-section format.

**How does it avoid inventing information?**  
`SKILL.md` requires every fact to cite a verbatim source excerpt. Missing owners, deadlines, thresholds, checks, and performers must be written as `[M#]` items with open questions. Conflicts keep both positions, and tentative ideas are not turned into steps. The validator enforces the mechanical parts of that contract.

**Can it use a meeting transcript as input?**  
Yes. Plain-text or Markdown transcripts work well. Speaker turns become `S#` source rows, and tentative or conflicting statements are flagged instead of treated as decisions.

**Does it need an internet connection or an API key?**  
The Python validator, DOCX generator, and tests need neither; they use only the standard library and local files. Running the skill requires an AI assistant or chat, which may have its own network, account, or subscription requirements.

**Does it create a Word document?**  
Yes. Once the validated SOP is marked set by its owner, `scripts/generate_annotator_docx.py --sop-set` turns a JSON annotation plan into a formatted annotator-guide `.docx` using only the standard library. Before that gate passes, the output is Markdown only.

**Does the annotator guide answer the missing-information questions?**  
No. Every open `M#` is carried into the guide with its original question, annotator guidance, and a proposed route. The guide tells the annotator to pause and ask, so unconfirmed policy never appears as an annotation rule.

**Do I need `python-docx` or Microsoft Word to generate the DOCX?**  
No. The generator builds the OOXML package itself. Word or LibreOffice can open the result, and the tests unzip the file and parse each XML part to check integrity and required content.

**Is the output a finished policy?**  
No. Every SOP title is marked `(Draft)` and carries a `Draft for owner review` status line. A process owner should answer the missing-information questions, review the final draft, and then mark it as set. The annotator guide is a proposed handoff: its labels, examples, value sets, and escalation routes still need owner confirmation where marked `Proposed`.

**What happens when validation fails?**  
Fix the generated SOP and rerun. Typical fixes are adding a missing `M#` row, using an owner label that exists in the Owners table, correcting a table column, or replacing a paraphrased quote with exact input wording.

**Can I customize the template or rules?**  
Yes. Fork the repository and edit `SKILL.md`, the constants in `scripts/validate_sop.py`, and the layout in `scripts/generate_annotator_docx.py`. If you change the SOP contract or plan schema, update the examples and tests in the same change. To change the bundled guide, edit its JSON plan and regenerate `annotator-guide.docx`; the test suite fails if the committed sample drifts from the generator output.

## Known limits

- **No semantic proof.** Passing validation does not prove the SOP is a complete or faithful reading of the notes. The validator checks structure and exact quotes; a human must confirm that each citation supports its sentence.
- **Verbatim matching is literal.** With `--input`, excerpts must match after whitespace is collapsed. Ellipses, typo fixes, curly-versus-straight quotes, translations, and paraphrases in the Sources table are rejected.
- **Location hints are not verified.** Labels such as `line 4` or `turn 2` are required but checked only for presence, not accuracy.
- **Judgment is still required.** Deciding whether a phrase is a decision, a suggestion, or a conflict depends on the agent following `SKILL.md`. The validator cannot reliably tell "we will" from "we might".
- **DOCX layout is intentionally plain.** The annotator guide uses a fixed A4 layout and built-in fonts, not a branded template. There are no images, custom headers, revision tracking, or PDF export; Word, LibreOffice, and other viewers may paginate slightly differently.
- **Guide quality is not validated.** The generator checks the plan's structure, references, statuses, and sample spans, but it cannot judge whether a label, example, value set, or escalation route is complete, accurate, or approved. `Proposed` and `Confirmed` are only as honest as the plan and the owner.
- **The owner-set gate is an explicit flag.** `--sop-set` records that the owner marked the SOP as set; the generator cannot verify that approval independently. Passing it early produces a guide for a SOP that was never set.
- **No in-place updates.** Every guide must be written to a new `--out` path. There is no edit, diff, or revision history for earlier DOCX files.
- **Fixed English SOP structure.** Headings, columns, and labels are English and exact, and the SOP has no localization or configurable template flag. The annotator guide has its own fixed English layout and covers one SOP per document.
- **Plain-text input only.** There is no PDF, DOCX, audio transcription, OCR, speaker diarization, or web lookup. Convert those to text first.
- **Missing information is only as good as the draft.** The validator requires valid `M#` rows and resolved references, but it cannot force every possible gap to be noticed or judge the quality of a question.
- **Single-document, draft-only scope.** There is no version merging, approval workflow, e-signature, compliance check, or guarantee that the documented process is safe or legal.
- **Sample data only.** This repository contains no production data, integrations, or model API, and claims no accuracy or time-saving benchmark.
- **Strict owner references.** A person or role used in Procedure or Checks must appear in the Owners table. A role mentioned only in passing must first become a sourced owner row or be marked missing.

## Contributing

Issues and pull requests are welcome. Before opening a PR:

1. Run `python -m unittest discover -s tests -v` and keep all tests passing.
2. Add or update tests for any change to the SOP contract, validator, or annotator-guide generator. If you change the bundled guide, regenerate `examples/01-vendor-invoice-intake/annotator-guide.docx` from its plan so the committed sample stays in sync.
3. Use fictional sample data only and never weaken the no-invention rules without documenting the trade-off.

## License

[MIT](LICENSE) © 2026 Siddharth Tyagi.
