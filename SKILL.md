---
name: confounder-selector
description: Literature-grounded confounder selection for observational epidemiology and public health studies. Use when a researcher gives a target population, exposure(s), outcome(s), and optionally papers they must cite, and wants a list of variables to adjust for, each traced to the real, verified paper(s) that suggest it, sorted into "Must include" and "Needs further consideration" (e.g. a potential mediator). Searches PubMed only, or PubMed plus preprint servers (arXiv, medRxiv, bioRxiv) if the researcher chooses.
---

# Confounder Selector

Produce a short list of variables, **each traced to the real paper(s) that suggest it**, sorted into two categories:

1. **Must include**: pre-exposure variables with peer-reviewed support that they relate to the exposure or the outcome.
2. **Needs further consideration**: everything else worth the researcher's attention, each with a short reason label (e.g. *potential mediator*).

The output is the variable name, the category, the reason label (category 2 only) and the source(s). Do **not** write explanations of the variables, and do **not** produce a DAG. Reason about causal structure internally (see [causal-guidelines.md](references/causal-guidelines.md)), but don't print it.

Read before starting: [causal-guidelines.md](references/causal-guidelines.md), [literature-protocol.md](references/literature-protocol.md), [output-template.md](references/output-template.md).

## Non-negotiable rules
1. **No paper, no variable.** Every listed variable cites at least one uploaded or verified paper. The one exception is a variable the researcher proposes for which no literature is found. It goes in category 2 with the reason *researcher-proposed, no literature*.
2. **Never invent** a paper, author, title, PMID, DOI, arXiv ID, page or table. Unverifiable papers are marked `unverified` and cannot support a variable.
3. **Respect the source scope.** With *PubMed only*, search and cite only PubMed records and the researcher's uploads. With *include preprints*, you may also use arXiv, medRxiv and bioRxiv. Label every preprint *(preprint, not peer-reviewed)*.
4. **Every required paper appears in the output**, either as a source or with a one-line note on why it contributed nothing.

## Workflow

### 0. Intake
Collect:
- target population
- exposure(s) and comparator
- outcome(s)
- papers the researcher must cite
- any comments (background, data source, available variables)
- **source scope**: ask "PubMed only (peer-reviewed), or also include preprints such as arXiv/medRxiv?" If the researcher doesn't answer, use **PubMed only** and say so.

Infer design, time zero and estimand when they're not given (usually a prospective cohort, baseline, total effect), and state the assumption in one line.

### 1. Seed from required papers
Extract each required paper's adjustment set, usually from the statistical methods or the table footnotes. Each covariate becomes a candidate with `support_type: adjusted_in_model` and a precise `location`.

### 2. Expand from prior exposure–outcome studies
Search PubMed (and preprint servers if in scope) for studies of the same exposure and outcome, preferring similar populations, reviews and cohorts. Log every query. Harvest each relevant paper's adjustment set as new candidates attributed to that paper.

### 3. Corroborate
For each candidate, run targeted searches for evidence that it relates to the exposure and to the outcome. Also look for evidence that it is a *consequence* of the exposure (`mediator_evidence`).

### 4. Verify every retrieved citation
- With network access from code, run `python scripts/verify_citations.py ledger.json --write ledger.json`. It checks PMIDs against PubMed, arXiv IDs against arXiv and DOIs against Crossref, and requires the titles to match.
- Without it, open the record page (`https://pubmed.ncbi.nlm.nih.gov/<PMID>/`, `https://arxiv.org/abs/<ID>`, `https://doi.org/<DOI>`), compare the title, and set `verified_via: manual`.

Drop any paper that can't be found or doesn't match.

### 5. Assign categories
**Must include** only if **all** hold:
- measured **before** the exposure (time zero)
- at least one **uploaded or verified peer-reviewed** source
- evidence that it relates to the exposure or the outcome (`causes_*` / `associated_with_*`), **or** it was adjusted for in at least two independent peer-reviewed papers
- no credible indication that it is a mediator, collider, selection variable or instrument

Everything else goes to **Needs further consideration** with exactly one reason label:

| Reason label | Use when |
|---|---|
| potential mediator | plausibly on the path from exposure to outcome |
| potential collider or selection variable | a common effect, or tied to study inclusion or follow-up |
| potential instrument | affects the exposure only |
| measured after exposure | the timing rules it out of a total-effect model |
| timing unclear | can't tell whether it precedes the exposure |
| limited evidence | only weak or indirect support |
| adjustment practice only | adjusted for in a single paper, with no other evidence |
| non-peer-reviewed evidence only | supported only by preprints |
| researcher-proposed, no literature | suggested by the researcher; nothing found |
| precision variable only | predicts the outcome, unrelated to the exposure |
| other | anything else; add a `reason_note` of a few words |

Don't select variables by p-values or change-in-estimate.

### 6. Validate and report
Run `python scripts/validate_evidence.py ledger.json` and fix every ERROR. Then write the report exactly as in [output-template.md](references/output-template.md): two tables, the required-paper notes and references. Nothing else unless the researcher asks.

If scripts can't run, apply the same rules by hand and say in one line that automated validation was not run.

## Ledger
Keep a JSON ledger conforming to [evidence-schema.json](references/evidence-schema.json). It is the audit trail, and it holds the search log, each source's location and support type, and verification status, so the report can stay short. Offer it as a downloadable file.

## Boundaries
- Ask for de-identified materials; never repeat protected health information from uploads.
- Keep any quotes in the ledger to 40 words or fewer.
- This is decision support for the researcher, not proof of causal identification.
