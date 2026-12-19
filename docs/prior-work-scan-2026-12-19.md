# Day-0 prior-work scan (2026-12-19)

Method: WebSearch + GitHub repo search. who.int, PMC, sciety and peerreviewcongress pages could not be fetched (network allowlist), so items marked "snippet" rest on search snippets only.

## Prior work

| Name | What | Features* | URL |
|---|---|---|---|
| WHO Global Observatory | % trials with enrollment year before registration year, 1999–2025, per region | 1 (aggregate) | https://www.who.int/observatories/global-observatory-on-health-research-and-development/monitoring/percent-of-trials-with-enrollment-year-preceding-registration-year |
| Holst & Carlisle 2024, *Trials* | "Retroactively prospective" registration from CT.gov history, 2015 cohort, ~1 in 50 | 5 | https://trialsjournal.biomedcentral.com/articles/10.1186/s13063-024-08029-5 |
| cthist (Carlisle) | R package: CT.gov + DRKS version histories | 5 (infra) | https://github.com/bgcarlisle/cthist |
| QUEST CTTD / IntoValue | German UMC transparency dashboard | 1, 4-ish | https://quest-cttd.bihealth.org |
| Cross-registration preprint (medRxiv 2025) | CT.gov/DRKS vs EUCTR mismatches, German UMCs | 3 | https://www.medrxiv.org/content/10.1101/2025.04.01.25325043.full.pdf |
| Fleminger & Goldacre 2018 | CT.gov vs EUCTR status discrepancies | 3 | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5841737/ |
| ctregistries | Regexes for trial IDs across registries | supports 3, 4 | https://github.com/maia-sh/ctregistries |
| ctrdata | R package aggregating CT.gov, EUCTR, CTIS, ISRCTN | supports 2, 3 | (RSM 2025) |
| TrialsTracker family | Results reporting, not registration timing | – | https://eu.trialstracker.net |
| COMPare | Manual outcome-switching audit | 6 (benchmark) | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6375128/ |
| RegCheck | Open-source LLM registration-vs-paper comparison, benchmarked on COMPare | 6 | https://arxiv.org/abs/2601.13330 |
| Peer Review Congress 2025 abstract | GPT-4o outcome changes, 27k FDA trials | 6 | peerreviewcongress.org (snippet) |
| *Clinical Trials* 2026 trial–publication pipeline | 46k trials, ~4.9% discrepancy | 6 | https://sage.cnpereading.com/doi/10.1177/17407745261491903 |
| Sciety Nov 2026 preprint | LLM pipeline on CT.gov registry changes | 5/6 | https://sciety.org/articles/activity/10.64898/2026.11.17.26368319 (snippet) |
| GitHub 2026: trialdiff, trialtrace, ct-endpoint-audit, outcome-switching | CT.gov history / endpoint amendments | 5, 6 | descriptions only |
| BMJ 2026 e086467 | Non-prospective registration in BMJ submissions | context | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12914382/ |

*Features: 1 retrospective registration per trial · 2 missing TRDS fields · 3 cross-registry conflicts · 4 citation-weighted ranking · 5 CT.gov history "retroactively prospective" · 6 LLM outcome switching.

## Crowded vs open
- Crowded: 6 (LLM outcome switching), 5 as a study (method + tool published), 1 at aggregate level.
- Apparently open (shallow scan): 1 per-trial & living across ICTRP; 2; 3 global & living; 4.

## Factual risks in the handover doc
1. ICTRP full weekly dataset appears to need an institutional request; crawling web service reportedly unavailable; no commercial/marketing use. Verify by emailing ictrpinfo@who.int.
2. No documented CT.gov API v2 history endpoint; cthist et al. use undocumented internal endpoints (broke in Jul 2023). Version history only exists for CT.gov (and DRKS).
3. New EU trials go through CTIS since 31 Jan 2025; whether CTIS feeds ICTRP is unverified.

## Alert keywords
Scholar: "retroactively prospective"; "retrospective registration" ICTRP; cthist; "cross-registration" trials discrepancies; "outcome switching" "large language model"; RegCheck; "WHO Trial Registration Data Set" completeness.
GitHub: watch bgcarlisle/cthist, bennettoxford/trialstracker, maia-sh/ctregistries; search `ictrp`, `"outcome switching"`, `clinicaltrials.gov history` sorted by updated.
