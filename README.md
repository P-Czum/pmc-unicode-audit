# Unicode preservation in biomedical bibliographic APIs — a PMC Open Access audit

Reproduction repository for a pre-registered audit of how four public biomedical
metadata APIs (PubMed E-utilities, Crossref, OpenAlex, Semantic Scholar) preserve
Unicode characters present in the PMC JATS XML abstract, on a simple random sample
of N=4,000 PMC Open Access research articles (publication year 2024).

**Headline result.** Two systematic, deterministic losses (upper 95% CI < 5%):
PubMed `<AbstractText>` preserves typographic Unicode in 0.6% of eligible abstracts
(12/2,113); OpenAlex preserves special whitespace in 0.0% (0/1,085). Mathematics and
Greek are preserved faithfully (>95%) by all four APIs. Crossref returns no abstract
for 24.6% of papers (publisher-correlated; Elsevier and ACS 0%).

This repository is a tool to reproduce the result, not a work diary.

## Preprint
Czuma P. *Invisible to humans, visible to machines: a preregistered audit of Unicode
fidelity across four biomedical bibliographic APIs.* arXiv:2606.24897 (2026).
DOI [10.48550/arXiv.2606.24897](https://doi.org/10.48550/arXiv.2606.24897).

## Pre-registration
OSF Registries (Open-Ended, registered 2026-06-04): https://osf.io/zjevr

## Companion paper
Czuma P. *Em-ergence of the em-dash…* (medRxiv preprint study applying this audit's
caution to the em-dash AI signal): https://osf.io/ucsqf

## Data availability
- **Per-paper matrix and processed data** (`p1_matrix_long.csv` and others) are
  archived on Zenodo: DOI [10.5281/zenodo.20556349](https://doi.org/10.5281/zenodo.20556349)
  (version 1.0.0). Version 1.1.1, DOI [10.5281/zenodo.24581445](https://doi.org/10.5281/zenodo.24581445),
  adds the per-record results of the exploratory analyses below.
- **Sampling frame** (PMC OA `oa_file_list.csv`) is public PMC FTP data and is NOT
  redistributed here; the frozen snapshot is identified by SHA-256
  `83bef966a0490916c5864a5d2be883eac03b9afe1473144356f28cce049690d4` (date 2026-06-04,
  pool size 709,947).
- All seeds = 20260603.

## Reproduce
```
pip install -r requirements.txt
python code/test_p1_extract_v1.py        # 36/36 frozen-extractor tests
python code/p1_analyze.py                # RQ1a/1b/2, Wilson/CP, FDR, Manski, funnel
python code/p1_per_codepoint.py          # per-codepoint table (manuscript Table 4)
python code/p1_e6_kappa.py               # mechanism-audit kappa + retention
```
**Assertions** (from the frozen matrix): PubMed×typographic 12/2113=0.6% (loss);
OpenAlex×whitespace 0/1085=0.0% (loss); math & Greek faithful in all four APIs;
coverage PubMed 3974/4000, Crossref 3017/4000, OpenAlex 3977/4000, S2 3933/4000;
JATS-positive funnel typo 2114 / math 639 / greek 448 / whitespace 1086;
E6 intra-rater κ=1.000, both loss cells retained (≥90% deterministic).

## Exploratory analyses of consequences for evidence synthesis (not preregistered)
Added in November 2026, after the registered results were known. They use the same frozen
API responses of 4 June 2026.
```
python code/p1_rsm_impact.py --rebuild   # needs the raw API responses in data/raw/p1_run/
```
- **Duplicate detection:** titles of the same paper served by two APIs, compared under six
  matching rules (exact, ASCII normalization, Unicode-aware normalization, the same with markup
  tags removed, Levenshtein similarity >= 0.95 and >= 0.90). Each normalization is also run with markup tags removed.
- **Literal phrase matching:** a phrase from the reference abstract searched in the API abstract.
- **Em dash prevalence** as seen through each source.

Results: `results/p1_rsm_impact_results.md` and `results/tables/p1_rsm_*.csv`. The raw responses
are not redistributed; the per-record results (identifiers and 0/1 outcomes) are in the Zenodo
record, version 1.1.1 (1.1.0 inserted a space where a markup tag was removed, which inflated one result; corrected). Additional dependencies: `rapidfuzz`, `lxml`.

## Structure
- `code/` — frozen instrument (`p1_codepoints_v1.csv`, `p1_extract_v1.py`,
  `test_p1_extract_v1.py`), pipeline (`p1_prescreen.py`, `p1_fetch.py`,
  `p1_common.py`, `p1_analyze.py`), mechanism audit (`p1_e6_*.py`),
  `p1_sensitivity_preprint.py`, `p1_per_codepoint.py`, `p1_tokenizer_divergence.py`.
- `results/tables/` — 12 canonical tables; `results/` — summaries, E6 verdicts,
  integrity audit, run logs.
- `data/processed/` — frozen analytic inputs (matrix via Zenodo).
- `docs/` — deviations log, methodology v3, blind-replication report.
- `submission/` — registered protocol. `draft/` — manuscript (PL source + EN).

## License
Code: MIT (see LICENSE). Text and figures: CC BY 4.0.

Sole author: Przemysław Czuma.
