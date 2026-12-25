# Customer Refund Request SOP (Draft)

> Draft for owner review. Built only from the provided source. `[S#]` = source excerpt; `[M#]` = missing detail.

## 1. Purpose
Log customer refund requests, check them against the delivery date, decline refunds when the order was delivered more than 14 days ago, and otherwise approve the refund and tell the customer by email. [S1][S2][S3]

## 2. Scope
- **In scope:** Customer refund requests, with the delivery date checked against a 14-day cutoff. [S1][S2]
- **Out of scope:** Not specified [M4].

## 3. Owners
| Owner | Responsibility | Source |
| --- | --- | --- |
| Support person | Logs each refund request in the refund sheet. | [S1] |
| Unassigned [M1] | Checks the delivery date, approves or declines the refund, and tells the customer by email. | [S2][S3][S4] |

## 4. Procedure
| # | Action | Owner | Source |
| --- | --- | --- | --- |
| 1 | Log each refund request in the refund sheet. | Support person | [S1] |
| 2 | Check the request against the delivery date. | Unassigned [M1] | [S2] |
| 3 | If the order was delivered more than 14 days ago, decline the refund. | Unassigned [M1] | [S2] |
| 4 | Otherwise, approve the refund and tell the customer by email. | Unassigned [M1] | [S3] |

## 5. Checks
| ID | Check | Done by | Source |
| --- | --- | --- | --- |
| C1 | Check the request against the delivery date; decline the refund if the order was delivered more than 14 days ago. | Unassigned [M1] | [S2] |

## 6. Edge Cases
| ID | Situation | Handling | Source |
| --- | --- | --- | --- |
| E1 | The order number is missing from the refund request. | Not specified [M2]; the notes state that no handling has been written down [S4]. | [S4][M2] |
| E2 | The refund is over $200. | Not specified [M3]; the notes are unsure whether extra approval is needed [S5]. | [S5][M3] |
| E3 | The order was delivered more than 14 days ago. | The refund is declined. | [S2] |

## 7. Missing Information
| ID | Missing detail | Why it matters | Question to ask |
| --- | --- | --- | --- |
| M1 | Who checks the delivery date and who can approve refunds; the notes leave both undecided [S4]. | The procedure has no assigned owner for checking, approving, or declining. | Who checks the delivery date, and who can approve refunds? |
| M2 | Handling when the order number is missing; the notes state that nothing has been written down [S4]. | A request without an order number cannot be matched to a delivery date using the stated procedure. | What should happen when a refund request is missing the order number? |
| M3 | Whether refunds over $200 need extra approval; the notes mark this as undecided [S5]. | Refund decisions may need an approval step that is not defined. | Do refunds over $200 need extra approval, and if so, from whom? |
| M4 | What is out of scope for the refund process; the notes state no exclusions. | Reviewers cannot tell where this process stops. | Which refund types or situations, if any, are outside this process? |

## 8. Sources
| ID | Exact input excerpt | Location |
| --- | --- | --- |
| S1 | When a customer asks for a refund, the support person logs the request in the refund sheet. | line 3 |
| S2 | Next, the request is checked against the delivery date: if the order was delivered more than 14 days ago, the refund is declined. | line 4 |
| S3 | Otherwise the refund is approved and the customer is told by email. | line 5 |
| S4 | We still need to decide who checks the delivery date and who can approve refunds, and nobody has written down what to do if the order number is missing. | line 6 |
| S5 | Not sure whether refunds over $200 need extra approval. | line 7 |
