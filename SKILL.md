---
name: notes-to-sop
description: Turn rough notes, meeting minutes, or a transcript into a draft SOP with a sourced purpose, scope, owners, numbered steps, checks, edge cases, and an explicit missing-information list. Use when asked to convert notes into an SOP, process document, runbook, or checklist. Never invents owners, deadlines, thresholds, tools, or approvals; unresolved details are flagged as missing instead. Once the owner marks the validated SOP as set, generate a DOCX annotator guide with proposed labels, sample examples, annotation types, a fictional worked sample, and human follow-up guidance.
---

# Notes to SOP

Turn the supplied notes or transcript into a **draft SOP for owner review**. You may organize, clarify, and format what the source says. You must not add policies, owners, deadlines, thresholds, tools, approvals, checks, or exceptions that the source does not state.

## Rules

1. **Facts need sources.** Every requirement, owner, action, check, and edge case must come from the supplied input and cite an exact excerpt as `[S#]`. Do not use outside knowledge or browse the web.
2. **Gaps go in Missing Information, not into the procedure.** Never guess. Write `Unassigned [M#]` or `Not specified [M#]` and add a matching row under `## 7. Missing Information`.
3. **Do not promote suggestions to decisions.** Words such as "should", "maybe", "could", "at some point", or an unanswered question are not agreed steps. Put the open point under Missing Information. The only exception is a requirement the notes clearly treat as decided (for example, "nothing gets published until it is approved").
4. **Preserve conflicts.** If the input names two possible approvers, rules, or values and does not settle them, record both and mark the point unresolved. Do not choose one.
5. **Keep names and roles as stated.** Do not turn a person into a job title, a job title into a named person, or one role into two. Capitalizing a name or label is fine.
6. **Do not silently repair the input.** Ambiguous phrases, missing conditions, and possible transcription errors become questions, not assumptions.
7. **Never overwrite the input.** Write the SOP to a new path (for example `<input-name>.sop.md`) or return it in the response. The examples in this skill are read-only sample data.
8. **This is a draft, not an approved policy.** Do not claim that anyone agreed to it.
9. **Generate the annotator guide only after the SOP is set.** Both gates must pass: `validate_sop.py` passes (with `--input` whenever the input is available) and the owner explicitly marks the SOP as set. Your own review, a draft, or an earlier request to write the SOP is not that approval. If either gate is missing, say which one and stop.
10. **The annotator guide proposes; it never adds policy or answers gaps.** Labels, annotation types, examples, allowed values, and follow-up routes are proposed for owner confirmation unless the owner confirmed them. Mark each `Proposed` or `Confirmed` honestly. Keep every open `[M#]` question unresolved in the guide, and use clearly labeled fictional sample data.
11. **Never overwrite any file.** Write the plan and the DOCX to new paths. The generator refuses to replace an existing `.docx`, and example files are read-only.

## Inputs and output

- **Input:** rough notes, meeting minutes, or a transcript, supplied by the user. It may have no punctuation, speaker labels, or timestamps.
- **Output:** one Markdown SOP in the format below. The gated annotator-guide stage at the end adds one JSON annotation plan and one DOCX after the owner marks the SOP as set.

If no notes are supplied, or the supplied file cannot be read, say what is missing and stop. Do not invent a process to fill the gap.

## Workflow

1. **Read the whole input.** If you cannot read it all, say so rather than guessing from part of it.
2. **Create source excerpts.** Assign `S1`, `S2`, ... in input order. For notes, use one bullet, sentence, or short contiguous passage per source. For transcripts, use one speaker turn per source. Copy the words exactly into the Sources table. Do not paraphrase there.
3. **Sort the facts.** Identify the purpose, scope, owners, actions, stated checks, stated edge cases, and explicit undecided or conflicting points.
4. **Draft the SOP** using the exact headings and tables below. Put procedure steps in the order the source gives them. Do not add a sequence the source does not support.
5. **List every gap that matters for execution or review.** Include:
   - an action with no stated owner;
   - a required approval or check with no stated performer;
   - a missing time limit, threshold, tool, input, or escalation path;
   - an unresolved conflict;
   - a tentative idea that was never agreed.
6. **Validate, then review manually.** After writing the output, run:
   `python scripts/validate_sop.py OUTPUT.md --input INPUT.txt`
   Fix every reported error. A passing validator checks the contract and quotes, not whether your interpretation is correct; still review the rules below.
7. **Stop at the draft unless the owner marks it set.** Do not generate the annotator guide until both gates in "After the SOP is set" pass.

## Output format

Use these headings in this order. Replace angle-bracket text with sourced content or a linked missing item. Do not add extra `##` sections.

```markdown
# <Process name> SOP (Draft)

> Draft for owner review. Built only from the provided source. `[S#]` = source excerpt; `[M#]` = missing detail.

## 1. Purpose
<What the process is for, in one or two sentences.> [S#]

## 2. Scope
- **In scope:** <what the process covers> [S#]
- **Out of scope:** <what it excludes, or `Not specified [M#]`>

## 3. Owners
| Owner | Responsibility | Source |
| --- | --- | --- |
| <name or role exactly as stated> | <what they are responsible for> | [S#] |
| Unassigned [M#] | <responsibility with no named owner> | [M#] |

## 4. Procedure
| # | Action | Owner | Source |
| --- | --- | --- | --- |
| 1 | <action> | <owner from section 3, or `Unassigned [M#]`> | [S#] |

## 5. Checks
| ID | Check | Done by | Source |
| --- | --- | --- | --- |
| C1 | <check stated or directly restated from the source> | <owner, or `Not specified [M#]`> | [S#] |

## 6. Edge Cases
| ID | Situation | Handling | Source |
| --- | --- | --- | --- |
| E1 | <situation> | <handling, or `Not specified [M#]`> | [S#] |

## 7. Missing Information
| ID | Missing detail | Why it matters | Question to ask |
| --- | --- | --- | --- |
| M1 | <what the input does not say> | <effect on carrying out or reviewing the SOP> | <open question ending in ?> |

## 8. Sources
| ID | Exact input excerpt | Location |
| --- | --- | --- |
| S1 | <words copied exactly from the input> | <line, turn, or section> |
```

## Section rules

- **Purpose:** one or two sentences grounded in the input. If no purpose is stated, write `Purpose not specified in the provided notes [M#].`
- **Scope:** exactly one `In scope` bullet and one `Out of scope` bullet. Each needs a citation. If a boundary is absent, say `Not specified [M#]`.
- **Owners:** one row per person or role that owns or performs something in the procedure. Use the label exactly as it appears in the procedure's Owner cells. For an unknown owner, use `Unassigned [M#]`. A known owner's row needs an `[S#]` citation; an unassigned row needs an `[M#]` citation.
- **Procedure:** every row needs a number, an action, an owner, and a citation. An action with no stated owner uses `Unassigned [M#]`. If the notes state no procedure at all, use one row: `| 1 | No procedure steps specified in the source [M#] | Unassigned [M#] | [M#] |`.
- **Checks:** include checks stated in the input or a direct verification of a stated requirement, such as confirming a required approval was recorded. Do not invent new controls. If no check is stated, use one row: `| C1 | No checks specified in the source [M#] | Not specified [M#] | [M#] |`.
- **Edge Cases:** include stated exceptions, branches, and known gaps in handling. If none are stated, use one row: `| E1 | No edge cases specified in the source [M#] | Not specified [M#] | [M#] |`.
- **Missing Information:** each row needs a distinct `M#`, a neutral statement of the gap, a practical reason it matters, and an open question ending in `?`. Do not include the answer you assume. Cite sources in this table when referring to what the notes did or did not say. If the input genuinely answers every required field and leaves no conflict or tentative item, replace the table with `- None identified from the provided notes.`
- **Sources:** every `S#` must have a row, and every row must be cited somewhere in sections 1-7. Copy the excerpt verbatim (whitespace may wrap) and give a location such as `line 4` or `turn 2`. Escape a literal `|` inside a table cell as `\|`. Do not include a source you never use.

## Citation and owner conventions

- Cite one source as `[S1]` and several as `[S1][S4]`.
- Every `[S#]` must have a matching row in Sources. Every `[M#]` must have a matching row in Missing Information.
- In Procedure and Checks, use the same owner label as the Owners table (citations stripped). For example, if Owners has `Priya`, use `Priya` in Procedure, not `Finance` or `Priya (AP)`.
- `Unassigned [M1]` means the action is sourced but no owner is stated. `Not specified [M6]` means a detail or performer is unknown. Both must point to a real missing row.
- Do not leave bare placeholders such as `TBD`, `TODO`, `???`, `<owner>`, or `[name]`. Use a linked `[M#]` instead.

## After the SOP is set: annotator guide (DOCX)

The annotator guide is a separate, gated stage. Generate it only when:

1. the SOP passes `python scripts/validate_sop.py OUTPUT.md --input INPUT.txt`, and
2. the owner explicitly marks the SOP as set (for example, "the SOP is set" or "approved as set for annotation").

If the owner asks for the guide before both gates pass, say which gate is missing and stop. Do not mark the SOP as set yourself.

### 1. Build the annotation plan

Save the plan as a new JSON file such as `PROCESS.annotator-plan.json`. Structure it like this:

```json
{
  "schema_version": 1,
  "guide": {"title": "...", "subtitle": "..."},
  "annotation_types": [
    {"name": "...", "purpose": "...", "when_to_use": "...", "example": "...", "follow_up": "..."}
  ],
  "labels": [
    {
      "name": "...", "definition": "...", "annotation_type": "<name from annotation_types>",
      "example": "...", "follow_up": "...", "status": "proposed"
    }
  ],
  "worked_sample": {
    "title": "...", "status": "proposed", "disclaimer": "...", "text": "...",
    "items": [{"span": "<verbatim in text>", "label": "<label name>", "type": "<annotation type name>", "note": "..."}]
  },
  "follow_ups": [
    {"topic": "...", "when": "...", "action": "...", "escalate_to": "..."}
  ],
  "gap_guidance": [
    {"id": "M1", "annotator_guidance": "...", "proposed_route": "..."}
  ]
}
```

Plan rules:

- **Required shape:** all top-level keys are required. `status` on a label or on `worked_sample` is optional and defaults to `"proposed"`; allowed values are `"proposed"` and `"confirmed"`. `worked_sample.disclaimer` is optional. Unknown fields, empty strings, duplicate label or type names, unknown type/label references, and sample spans that do not occur verbatim in `worked_sample.text` are rejected.
- **Labels:** derive labels from the records and checks in the SOP. For the vendor invoice example that means labels such as Vendor name, Invoice number, Amount, PO match, and Approval recorded. Each label needs a definition of what to annotate, one sample example, its annotation type, and what the human annotator does when the value is missing, unreadable, ambiguous, or contradictory. Use labels the owner supplied; otherwise mark them `"proposed"`.
- **Annotation types:** define each type's purpose, when to use it, an example, and what to do when unsure. When the owner has not defined a set, use `Text span`, `Single-label classification`, and `Verification`. Any closed value set (for example `Matched | Not matched`) belongs in the label definition or example and stays proposed until the owner confirms it.
- **Worked sample:** use clearly labeled fictional data only. Every `items[].span` must occur verbatim in `worked_sample.text`; every item's `label` and `type` must name an existing label and annotation type. Do not copy real people, vendors, customers, invoices, or other data from the notes into the sample.
- **Human follow-ups and escalation:** cover at least missing or unreadable fields, a record needed for a check that is absent, a case that fits no label or allowed value, annotator disagreement, and gaps in the SOP. Say what the annotator does (record, pause, route) and where to escalate. Name only owners or roles that appear in the SOP, or write `process owner — not named in the notes`. Treat every route as proposed until the owner confirms it.
- **Gaps:** `gap_guidance` may be empty, but every `id` must exist in the SOP's `## 7. Missing Information`. For each `M#`, write guidance that keeps the gap unresolved: pause the item, record only what is visible, and route the question. Do not answer the question or assign a new rule. Every SOP `M#` is included in the DOCX even if it has no guidance row.

`examples/01-vendor-invoice-intake/annotator-guide-plan.json` is the complete worked example of this schema.

### 2. Generate and verify the DOCX

```bash
python scripts/validate_sop.py OUTPUT.md --input INPUT.txt
python scripts/generate_annotator_docx.py OUTPUT.md PLAN.json --out annotator-guide.docx --sop-set --input INPUT.txt
```

- The generator re-runs SOP validation itself. `--sop-set` is the owner gate: pass it only after the owner marks the SOP as set.
- `--out` must be a new path. The generator refuses to overwrite an existing file and never modifies the SOP, plan, input, or any existing output.
- Exit codes: `0` guide written; `1` invalid SOP or invalid plan (every error is listed; fix and rerun); `2` usage, missing gate, I/O error, invalid JSON, or existing output path.
- If generation fails, do not present a partial or stale file as complete.

### 3. What the generated DOCX contains

- Title and gate status: guide title, owner-set SOP reference, and a notice that Proposed items await confirmation.
- SOP summary: purpose, scope, named owners, procedure, checks, edge cases, counts, and source count, extracted from the validated SOP.
- Labels: each label with its proposed/confirmed status, annotation type, fictional sample example, definition, and annotator follow-up.
- Annotation types: purpose, when to use, example, and what to do if unsure.
- Fictional worked sample: the clearly marked sample text, then each proposed span with its label, type, and annotator note.
- Human annotator follow-up and escalation: topic, when it applies, what the annotator does, and the proposed escalation route.
- Unresolved SOP gaps: every `M#` with its missing detail, question to ask, annotator guidance, and proposed route. None is answered.
- Closing statement that the guide does not approve the process, add policy, or replace the SOP.

### 4. Report back

- Give the DOCX path, the SOP and plan it used, and the labels, annotation types, and gaps it carries.
- State plainly that Proposed labels, examples, value sets, and escalation routes need process-owner confirmation before annotation starts.

## Before returning

Review these checks yourself, in addition to running the validator:

- [ ] Every fact in sections 1-6 is supported by an `[S#]` whose excerpt appears verbatim in the input.
- [ ] Every unclear or undecided point is an `[M#]` row and an open question, not a guessed step.
- [ ] No tentative comment became a procedure step or control.
- [ ] Conflicts show both positions and do not pick a winner.
- [ ] Every owner is stated in the input or is `Unassigned [M#]`.
- [ ] Every procedure owner matches the Owners table.
- [ ] The output is marked Draft and was written to a path other than the input.
- [ ] `validate_sop.py` passes with `--input`.
- [ ] If an annotator guide was generated: validation passed and the owner explicitly marked the SOP as set first.
- [ ] Labels and the worked sample are marked Proposed or Confirmed, and the worked sample is fictional.
- [ ] Every `M#` gap remains unresolved in the guide, with its open question and no invented answer.
- [ ] The guide DOCX and plan were written to new paths; no input, SOP, plan, or existing output was modified.

## Validation errors

`scripts/validate_sop.py` checks the structure, table columns, citations, owner references, obvious placeholders, and (with `--input`) that each source excerpt occurs verbatim in the input after whitespace normalization. It exits `0` on success, `1` for an invalid SOP, and `2` for usage or I/O errors. It never writes files. If validation fails, fix and rerun; do not present an invalid output as complete.

`scripts/generate_annotator_docx.py` re-validates the SOP, validates the annotation plan, and writes a new DOCX only when `--sop-set` is passed. It exits `0` when the guide is written, `1` for an invalid SOP or plan, and `2` for usage, missing gate, I/O, invalid JSON, or existing-output errors.
