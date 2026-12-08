# Challenge Requirements — BlockJump Challenge 2 (Digital Product Passports)

| Field | Value |
|---|---|
| Source title | *BlockJump Open Innovation Challenges — Challenge 2 of 3: "Product passports buyers can trust."* |
| Source URL | https://kutia.net/wp-content/uploads/2026/11/BlockJump_Challenge_2_-_Digital_Product_Passports_v1.2.pdf |
| Document version | v1.2 (from filename; the PDF itself shows no version number) |
| Pages | 1 |
| Access date | 2026-12-08 |
| Access method | HTTP download. A plain request was blocked by a Cloudflare challenge (HTTP 403). The file downloaded with a browser user agent. |

> Everything below was read directly from the PDF. Anything we add ourselves is labelled **[interpretation]**.

## 1. Challenge statement (verbatim summary)

Build a **PoC** that **creates and manages Digital Product Passports through the Compellio Registry API**. It records a product's **origin, composition, lifecycle *or* compliance data**. The PoC must show:

1. how a **manufacturer creates** the passport, and
2. how a **buyer, regulator or recycler reads and trusts** the information.

"Your interpretation. The examples are starting points, not requirements. You choose the problem, the users and the design; what counts is a working PoC that uses the Compellio Registry API."

## 2. Mandatory submission items

| ID | Requirement | Notes |
|---|---|---|
| SUB-1 | **Report**, at most **4 pages**, on **Compellio's template** | We do **not** have the template yet. This is an open question (Q-01). |
| SUB-2 | **Code repository**, public or private. If private, give Compellio access. | We need Compellio's GitHub account name if the repo stays private (Q-02). |
| SUB-3 | **Demo video**, **2 minutes**, showing the working PoC | |
| SUB-4 | **Registry API integration** | "Without all three, and the Registry API integration, a submission is not scored." |

The PDF does not say how or where to submit. This is an open question (Q-03).

## 3. Judging criteria

| Criterion | Weight | Official guiding question |
|---|---|---|
| Scope and functionality | **70 %** | "Does it work, use the Registry API properly and match the report?" |
| Plan to adoption | **30 %** | "Is there a real user and buyer, and a way to reach them?" |

The PDF also says: "the Registry API integration is what is judged technically." You may build the interface with AI tools.

**[interpretation]** We should put engineering effort where the 70 % is judged: correct and visible Registry API use (register, update/version, read, verify), a PoC that works, and a report that matches what the demo shows. A polished UI is still useful but secondary. Overclaiming in the report costs points ("match the report").

## 4. Key dates (2026)

| Date | Event |
|---|---|
| Mon 16 Nov | Call opens |
| **Sun 13 Dec, 23:59 CET** | **Submission deadline** |
| 14–16 Dec | Evaluation by Compellio |
| Thu 17 Dec | Selection Day (online) |
| Fri 18 Dec | Award ceremony |

**Reverification:** this matches the deadline given in the project brief (13 Dec 2026, 23:59 CET). On 2026-12-08 there are about **5.5 days** left.

## 5. Eligibility

- Individuals and teams, ideally 2 to 5 people, who are **registered residents of Kosovo**: BlockJump graduates and students, University of Prishtina students, startups, companies and public-sector teams.
- **One challenge per team, one team per person.**
- The team must confirm eligibility itself (Q-04).

## 6. Prizes and IP

- Prizes per challenge: Gold €1,500, Silver €800, Bronze €400.
- "Your PoC stays yours. Compellio and Kutia may promote it to attract pilot funding."

## 7. Other statements

- "A working PoC takes a couple of days." The organisers expect a small, working PoC, not a product.
- Questions go to the "challenge support channel". The PDF does not name the channel (Q-05).

## 8. Conflicts with the project brief

| Topic | Project brief | Official source | Resolution |
|---|---|---|---|
| Scope | Full multi-tenant platform: 15 tables, RBAC, evidence, lifecycle approvals, CI, backups | "A working PoC takes a couple of days" | We follow the official scope and cut hard (see [MVP_SCOPE.md](../MVP_SCOPE.md), ADR-008). |
| Evaluation | "approximately 70/30" | Exactly 70 % / 30 % | Confirmed. |
| Deliverables | "report ≤4 pages, 2-min video" | Same, plus "on Compellio's template" | Template still needed (Q-01). |

## 9. Website and other official sources

- The competition page https://kutia.net/block-jump-kosovo/open-innovation-challenges/ was not read in this session. kutia.net serves Cloudflare challenges to automated clients.
- No FAQ, report template or separate submission instructions were found. **Status: NOT VERIFIED.** Ask the team or the support channel.

## Open questions

| ID | Question | Owner |
|---|---|---|
| Q-01 | Where is "Compellio's template" for the report? | Both |
| Q-02 | Which GitHub account should get access if the repo is private? | Both |
| Q-03 | How and where do we submit (form, email, portal)? | Both |
| Q-04 | Do both developers meet the Kosovo residency rule? | Both |
| Q-05 | What is the "challenge support channel" (Discord, Slack, email)? | Both |
