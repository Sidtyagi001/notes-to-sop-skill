---
name: notes-to-sop
description: Turn rough notes, meeting minutes, or a transcript into a draft SOP with a sourced purpose, scope, owners, numbered steps, checks, edge cases, and an explicit missing-information list. Use when asked to convert notes into an SOP, process document, runbook, or checklist. Never invents owners, deadlines, thresholds, tools, or approvals; unresolved details are flagged as missing instead.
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

## Inputs and output

- **Input:** rough notes, meeting minutes, or a transcript, supplied by the user. It may have no punctuation, speaker labels, or timestamps.
- **Output:** one Markdown document in the format below.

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

## Validation errors

`scripts/validate_sop.py` checks the structure, table columns, citations, owner references, obvious placeholders, and (with `--input`) that each source excerpt occurs verbatim in the input after whitespace normalization. It exits `0` on success, `1` for an invalid SOP, and `2` for usage or I/O errors. It never writes files. If validation fails, fix and rerun; do not present an invalid output as complete.
