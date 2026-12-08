# Literature retrieval and citation verification protocol

## Source scope
The researcher chooses one, recorded as `question.source_scope`:

| scope | search | cite |
|---|---|---|
| `pubmed_only` (default) | PubMed | PubMed records + uploads |
| `include_preprints` | PubMed, plus arXiv, medRxiv, bioRxiv | all of these + uploads |

Preprints get `peer_reviewed: false`. A preprint can support a variable, but a variable supported **only** by preprints goes to *Needs further consideration* with the reason *non-peer-reviewed evidence only*. When a preprint has since been published in a journal, cite the journal version.

Preprint search entry points: the alphaXiv connector (searches arXiv and medRxiv; log its searches with `source: alphaxiv`), or `https://arxiv.org/search/` (or the arXiv API, `https://export.arxiv.org/api/query?search_query=...`), `https://www.medrxiv.org/search/`, `https://www.biorxiv.org/search/`. medRxiv/bioRxiv DOIs start with `10.1101/`.

## Searching
1. Log every search in `search_log` with `source` (`pubmed`, `arxiv`, `medrxiv`, `biorxiv`, `other`), `query`, `date` (YYYY-MM-DD), `purpose` and, if visible, `n_results`. Never log a query you did not run.
2. Use one set of searches per purpose:
   - `exposure_outcome_studies`: e.g. `(exercise[tiab] OR "physical activity"[tiab]) AND ("blood pressure"[tiab] OR hypertension[tiab]) AND (cohort[tiab] OR prospective[tiab])`
   - `candidate_exposure_link` / `candidate_outcome_link`: e.g. `smoking[tiab] AND "physical activity"[tiab]`
   - `review`: `... AND (systematic review[pt] OR meta-analysis[pt])`
3. Prefer reviews and prospective cohorts in a similar population. Include counterevidence.
4. Snippets from a search engine are not evidence. Read at least the abstract, and set `access_level` to what you actually read.

## Recording evidence
Each variable→paper link is one `evidence` item with `paper_id`, `support_type` and `location`. `finding` and `quote` are optional and stay in the ledger; they are not printed in the report.

| support_type | meaning |
|---|---|
| `adjusted_in_model` | the paper adjusted for it |
| `causes_exposure` / `causes_outcome` | trial, strong longitudinal design, or a review concluding causality |
| `associated_with_exposure` / `associated_with_outcome` | an observed association |
| `mediator_evidence` | the variable is affected by the exposure |
| `counterevidence` | evidence against a relationship |

## Verification
| status | meaning |
|---|---|
| `verified` | record found (PubMed / arXiv / Crossref / publisher page) **and** title matches |
| `unverified` | not yet checked, or no identifier |
| `mismatch` | the identifier points to a different paper, or a preprint is marked peer-reviewed |
| `not_found` | the identifier does not exist |
| `not_applicable` | uploaded material without an identifier |

`scripts/verify_citations.py` does this automatically when the network is reachable. Otherwise verify by hand and set `verified_via: manual`.

## Rules enforced by `validate_evidence.py`
- Every variable needs at least one uploaded or verified source, unless it is `researcher_proposed`, which must then be in *further consideration*.
- **Must include** requires:
  - a peer-reviewed (or uploaded) source
  - pre-exposure timing
  - exposure/outcome evidence, or adjustment in at least two such papers
- **Further consideration** requires a reason label (and `reason_note` for `other`).
- With `pubmed_only`, no non-PubMed paper or search may appear.
- No variable may cite a `mismatch` / `not_found` paper.
- Retrieved papers marked `verified` carry a PMID, DOI or arXiv ID, and their searches appear in `search_log`.
- Every `required: true` paper is cited or carries a `required_note`.
