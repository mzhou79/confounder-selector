# Causal reasoning guidelines

Use this reasoning to assign each variable to *Must include* or *Needs further consideration*. Do it internally: the report shows only the category, a reason label and sources, with no DAG and no explanations.

## Target question first
Specify population, eligibility, time zero, exposure intervention/comparison, outcome horizon, and estimand. Confounding is relative to the specified exposure–outcome effect, not an intrinsic property of a variable. For total effects, avoid conditioning on descendants of exposure on the causal pathway.

## Roles and where they go
| Role | Category | Reason label |
|---|---|---|
| **Confounder:** a pre-exposure cause of the exposure and/or outcome, or a defensible proxy for a common cause | Must include, if the evidence rules are met | — |
| **Mediator:** on an exposure → variable → outcome path; usually excluded for a total effect | Further consideration | potential mediator |
| **Collider / selection variable:** a common effect, or tied to inclusion, follow-up or censoring; conditioning can open a non-causal path | Further consideration | potential collider or selection variable |
| **Instrument:** affects the outcome only through the exposure; adjusting can amplify residual bias | Further consideration | potential instrument |
| **Precision covariate:** predicts the outcome but is unrelated to the exposure | Further consideration | precision variable only |
| A confounder by role, but measured after exposure or with unclear timing | Further consideration | measured after exposure / timing unclear |

## Required checks
1. Establish temporal ordering, especially BMI, comorbidities, medication use, and healthcare utilization.
2. Think through shared causes, common effects and competing causal structures. Any plausible mediator, collider or instrument reading moves the variable to *further consideration*.
3. Assess whether adjustment would open a collider path or block part of the intended total effect.
4. Recognize that age/sex or a published model's covariates are not universally required confounders.
5. Distinguish covariate selection from estimation: no single set is universally optimal across designs and estimands.
6. Avoid automated causal certainty. The two categories are a starting point for the researcher's own judgment.
7. Consider selection bias, time-varying confounding, informative censoring, measurement error, positivity, and missingness.

## Default principle: modified disjunctive cause criterion
VanderWeele TJ. Principles of confounder selection. *Eur J Epidemiol.* 2019;34(3):211–219. PMID 30840181; doi:10.1007/s10654-019-00494-6 (verified on PubMed 2026-11-16).

When you can say, for each pre-exposure covariate, whether it causes the exposure and/or the outcome, but cannot specify the full causal structure (the usual case):
1. Adjust for each pre-exposure covariate that is a cause of the exposure, the outcome, or both.
2. Exclude variables known to be instruments (causes of the exposure with no other path to the outcome).
3. Include good proxies for unmeasured common causes of exposure and outcome.

Variables meeting step 1 (with the evidence rules in SKILL.md) are *Must include*. Known instruments go to *further consideration* (potential instrument). Proxies meeting step 3 can be *Must include* if their evidence is peer-reviewed.

## Exercise → blood pressure example
Age and socioeconomic context may be pre-exposure common causes worth investigating. BMI may be a pre-exposure common cause **or** partly a mediator of sustained exercise, depending on time zero and history. Smoking may be a marker of shared behavioral/social causes; causal status must be justified. So BMI typically lands in *further consideration* (potential mediator, or timing unclear), unless it was clearly measured before exercise began. Never present a variable as *Must include* without source-specific evidence.
