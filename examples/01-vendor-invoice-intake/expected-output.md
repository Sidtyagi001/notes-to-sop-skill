# Vendor Invoice Intake SOP (Draft)

> Draft for owner review. Built only from the provided source. `[S#]` = source excerpt; `[M#]` = missing detail.

## 1. Purpose
Ensure every vendor invoice has a matching purchase order before finance pays it. [S1]

## 2. Scope
- **In scope:** All vendor invoices. [S2]
- **Out of scope:** Employee expense claims. [S2]

## 3. Owners
| Owner | Responsibility | Source |
| --- | --- | --- |
| Priya | Finance coordinator. Receives invoices in the shared AP inbox, checks each invoice against its purchase order, marks matches in the AP tracker, emails vendors for corrected invoices, and schedules payment after approval. | [S3][S4][S5][S7] |
| Dev | Finance manager. Reviews and approves every matched invoice in the AP tracker. | [S6] |

## 4. Procedure
| # | Action | Owner | Source |
| --- | --- | --- | --- |
| 1 | Receive vendor invoices in the shared AP inbox and check each invoice against its purchase order. | Priya | [S3] |
| 2 | If the invoice matches the purchase order, mark it "matched" in the AP tracker. | Priya | [S4] |
| 3 | If the invoice does not match the purchase order, email the vendor to ask for a corrected invoice. | Priya | [S5] |
| 4 | Review and approve every matched invoice in the AP tracker. | Dev | [S6] |
| 5 | After approval, schedule payment for the next payment run. | Priya | [S7] |

## 5. Checks
| ID | Check | Done by | Source |
| --- | --- | --- | --- |
| C1 | Before approval, confirm the invoice number, vendor name, and amount match the purchase order. | Priya | [S3][S8] |
| C2 | Before payment is scheduled, confirm that Dev's approval is recorded in the AP tracker. | Not specified [M3] | [S9] |

## 6. Edge Cases
| ID | Situation | Handling | Source |
| --- | --- | --- | --- |
| E1 | The invoice does not match the purchase order. | Email the vendor to ask for a corrected invoice. | [S5] |
| E2 | The vendor never responds to the correction request. | Not specified [M1]; the notes state that no decision has been made [S10]. | [S10][M1] |

## 7. Missing Information
| ID | Missing detail | Why it matters | Question to ask |
| --- | --- | --- | --- |
| M1 | What to do if a vendor never responds to a correction request; the notes state that no decision has been made [S10]. | A non-responsive vendor leaves the invoice unresolved, with no next action. | What should the team do if a vendor never responds to a correction request? |
| M2 | Deadline for a vendor to send a corrected invoice; the notes state that no deadline has been set [S11]. | Without a deadline, the team has no agreed point at which to check on the correction. | What deadline should apply for a vendor to send a corrected invoice? |
| M3 | Who confirms that Dev's approval is recorded before payment is scheduled; the notes require the check but do not say who performs it [S9]. | The check is required, but it is unclear who is accountable for completing it. | Who should confirm that Dev's approval is recorded before payment is scheduled? |

## 8. Sources
| ID | Exact input excerpt | Location |
| --- | --- | --- |
| S1 | Goal: every vendor invoice must have a matching purchase order before finance pays it. | line 3 |
| S2 | This process covers all vendor invoices. It does not cover employee expense claims. | line 4 |
| S3 | Priya is the finance coordinator. Priya receives invoices in the shared AP inbox and checks each invoice against its purchase order. | line 5 |
| S4 | If the invoice matches the purchase order, Priya marks it "matched" in the AP tracker. | line 6 |
| S5 | If the invoice does not match the purchase order, Priya emails the vendor to ask for a corrected invoice. | line 7 |
| S6 | Dev, the finance manager, reviews and approves every matched invoice in the AP tracker. | line 8 |
| S7 | After approval, Priya schedules payment for the next payment run. | line 9 |
| S8 | Check before approval: invoice number, vendor name and amount must match the purchase order. | line 10 |
| S9 | Check before payment is scheduled: Dev's approval must be recorded in the AP tracker. | line 11 |
| S10 | If a vendor never responds, we have not decided what to do. | line 12 |
| S11 | We also did not set a deadline for the vendor to send a corrected invoice. | line 13 |
