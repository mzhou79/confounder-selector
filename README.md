# Confounder Selector v3.0

An agent skill (open Agent Skills / `SKILL.md` format) for **literature-grounded confounder selection** in observational epidemiology. You give it a target population, exposure(s), outcome(s) and the papers you must cite. It returns a short list of variables in two groups, **Must include** and **Needs further consideration** (with a reason label such as *potential mediator*), each traced to the real paper(s) that suggest it. You choose whether to search PubMed only or also include preprints (arXiv, medRxiv, bioRxiv).

Research decision support only; it does not replace domain expertise or prove causal identification.

## What's new in v3
- **Two categories instead of causal-role labels.** *Must include*: pre-exposure, peer-reviewed support linking the variable to the exposure or outcome, no mediator/collider/instrument concern. *Needs further consideration*: everything else, with one reason label.
- **Source scope.** *PubMed only* (default) or *include preprints* (arXiv, medRxiv, bioRxiv). Preprints are labeled, and a variable supported only by preprints can't be *Must include*. The citation checker verifies arXiv IDs and flags preprints marked as peer-reviewed.
- **Minimal output.** Variable name, category, reason label and source(s), with no explanations and no DAG. Details stay in the evidence ledger.
- Removed `scripts/dag_tools.py`. Ledger schema is now v3.0.

## v2
- **Provenance is enforced, not just requested.** The validator rejects any recommended confounder that lacks support from an uploaded or verified paper, any citation to a paper that failed verification, uncited required papers, and post-exposure adjustment for a total effect.
- **Real citation checking.** `scripts/verify_citations.py` looks up every PMID in PubMed (E-utilities) and every DOI in Crossref, and requires the title to match. Fabricated or mismatched identifiers come back as `not_found` / `mismatch`.
- **Seed → expand → corroborate workflow.** Start from the adjustment sets in your required papers, harvest adjustment sets from prior studies of the same exposure and outcome, then run targeted searches for each candidate's links to the exposure and to the outcome.
- **Claim-level evidence.** Each variable–paper link records what the paper shows (adjusted in model vs. causes/associated with exposure or outcome vs. mediator evidence), where (table/section), and a short finding.
- VanderWeele's (2019) modified disjunctive cause criterion as the default selection principle.
- The schema is now the single source of truth (the validator reads `evidence-schema.json`; uses `jsonschema` if installed, with a built-in fallback).

## Web app

A no-install web version lives at **https://claude.ai/artifact/XpREDy3HH1fvNEQVCnfFJn** (source: `web/index.html`). Researchers enter the target population, exposure(s), outcome(s), papers they must cite (PDF/text upload or PMIDs/DOIs) and free-text comments, and choose **PubMed only** or **PubMed + preprints** (arXiv and medRxiv, via the alphaXiv connector). The page infers design, estimand and time zero itself. It returns the v3 output: a *Must include* table and a *Needs further consideration* table with reason labels, each variable with its sources, plus references and a downloadable ledger.

How it keeps citations real: the page itself runs every search and fetches every record through the PubMed and alphaXiv connectors. Claude only sees those records and can cite only them (or your uploads). Any other citation is stripped. The v3 category rules are then applied in JavaScript (the same rules as `scripts/validate_evidence.py`), so a variable that breaks them is moved or removed before the report is shown. Ledgers produced by the page pass the Python validator.

Requirements for each user: a Claude account (the analysis uses their own Claude usage) and the free PubMed connector (claude.ai → Settings → Connectors). The preprint option also needs the alphaXiv connector and an alphaXiv sign-in. The owner shares the page from its claude.ai page. The page runs only inside claude.ai.

## Layout
```
SKILL.md                         workflow and rules the model follows
references/causal-guidelines.md  causal roles, disjunctive cause criterion
references/literature-protocol.md search, evidence recording, verification rules
references/output-template.md    report format (two tables + sources)
references/evidence-schema.json  ledger schema (v3.0)
scripts/verify_citations.py      PubMed/arXiv/Crossref lookup (needs network)
scripts/validate_evidence.py     structure, provenance and category checks (offline)
tests/                           unit tests (no network needed)
```

## Install

**ChatGPT.** Zip the folder so that `SKILL.md` is at the top level of the zip:
```bash
zip -r confounder-selector.zip SKILL.md references scripts agents LICENSE
```
Then go to Skills → Create → Upload from your computer. On a university workspace, the workspace owner controls who can install and share skills.

ChatGPT's code sandbox may not be able to reach PubMed. In that case the skill falls back to manual verification through browsing. For reliable live retrieval, pair it with a PubMed connector (MCP server), e.g. by packaging the skill as a plugin that bundles the connector.

**Claude.** Upload the same zip under Customize → Skills (Claude.ai), or copy the folder to `~/.claude/skills/confounder-selector/` (Claude Code). Enable web search or a PubMed connector for retrieval.

**Codex / other agents.** Place the folder wherever the agent discovers skills; `agents/openai.yaml` supplies display metadata.

## Use
> Use Confounder Selector. Population: adults 40–75 without hypertension. Exposure: exercise ≥30 min/day vs less. Outcome: systolic BP at 5 years. PubMed only. Required paper attached.

Say "include preprints" to also search arXiv, medRxiv and bioRxiv.

## Scripts
```bash
python scripts/verify_citations.py ledger.json --write ledger.json   # needs network
python scripts/validate_evidence.py ledger.json [--strict]
python -m unittest discover -s tests -v
```
`NCBI_API_KEY` (optional) raises the PubMed rate limit; `CONTACT_EMAIL` identifies you to NCBI/Crossref.

## Validation boundaries
`verify_citations.py` confirms that a paper exists (PubMed, arXiv or Crossref) and matches its title. It does **not** confirm that the paper supports the claim attributed to it; that still needs a human to read the paper. Real-world evaluation needs blinded expert review of role decisions and test cases such as: inaccessible PDFs, ambiguous timing, mediators (post-baseline BMI), colliders/selection (study participation), uploaded papers without PMIDs, no network access, and contradictory evidence.

## Publishing
Don't commit patient data, copyrighted PDFs, secrets or private university materials. Attach `confounder-selector.zip` to a GitHub release for easy installation.

## License
MIT; see LICENSE.
