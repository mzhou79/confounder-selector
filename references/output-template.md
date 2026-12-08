# Report format

Keep the report this short. No explanations of variables, no DAG, no extra sections unless the researcher asks.

---

**Study:** {population} · Exposure: {exposure} · Outcome: {outcome}
**Sources searched:** PubMed only *(or: PubMed + arXiv/medRxiv/bioRxiv preprints)* · {date}
**Assumed:** {one line, only if design/time zero/estimand were inferred}

## 1. Must include

| Variable | Source(s) |
|---|---|
| Age | Uploaded study [U1]; Smith 2019 [3] |
| Sex | Lee 2021 [5]; Garcia 2018 [6] |

## 2. Needs further consideration

| Variable | Reason | Source(s) |
|---|---|---|
| BMI at follow-up | potential mediator | Lee 2021 [5] |
| Sleep duration | non-peer-reviewed evidence only | Chen 2024 [8] *(preprint, not peer-reviewed)* |
| Household income | researcher-proposed, no literature | — |

*The rows above illustrate the format only; they are not real findings.*

## Required papers
One line each: which variables it contributed, or why it contributed none.

## References
A numbered list: first author, year, title, journal (or "arXiv"/"medRxiv"/"bioRxiv"), and a link (PubMed, DOI or arXiv). Mark uploads `[uploaded]` and preprints `(preprint, not peer-reviewed)`. If records came from PubMed, add: "Retrieved from PubMed."

---

## Rules for the tables
- **Source(s)** = first author + year + reference number, linked. Up to three sources per variable; the full list is in the ledger.
- **Reason** = exactly one label from the list in SKILL.md step 5, never a sentence. With `other`, add the few-word note.
- List the variables in each table roughly by strength of evidence, strongest first.
- If a table is empty, write "None".
- Offer the evidence ledger (JSON) as a download beneath the references.
