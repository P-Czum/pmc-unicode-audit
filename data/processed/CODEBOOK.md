# CODEBOOK — `stage2_em_extraction.csv` / `stage2_em_extraction_with_doidate.csv`

Per-paper measurements extracted from medRxiv JATS XML (S3 Text-and-Data-Mining bucket).
One row = one preprint version. Frozen at commit `21b65fd`. The `_with_doidate` variant
adds the single column `deposit_date_doi` (see `code/derive_doi_dates.py`); all other
columns are identical.

**Primary cohort** (the analysis population, N = 69,632): `version == 1` AND
`2020-01-01 <= deposit_date_doi <= 2025-12-31` AND `disc_len >= 500`.
**Era split:** `post_ChatGPT = 1` if `deposit_date_doi >= 2022-11-30`, else `0`.

## Identifiers and dates

| Column | Type | Meaning |
|---|---|---|
| `doi` | string | medRxiv DOI. Two prefixes occur: `10.1101/…` and (from Dec 2025) `10.64898/…`. |
| `year` | int | Year parsed from DOI; coarse, for reference only. |
| `deposit_date` | date | **Defaulted to `YYYY-01-01` (year granularity only — 8 unique values).** Do NOT use for the era split. Retained unchanged from the pre-analysis extraction for audit. |
| `deposit_date_doi` | date | **Canonical deposit date**, derived from the DOI date segment `YYYY.MM.DD` (`code/derive_doi_dates.py`). Empty only for 2019-format DOIs (out of window). Use this for cohort window and era split. |
| `version` | int | Preprint version. Primary cohort uses `version == 1` (first deposit). |

## Section measurements

For each IMRaD-style section, two columns: `<sec>_len` (character count of **prose only**)
and `<sec>_em` (count of em-dash U+2014 in that prose). Non-prose is stripped before
counting: tables, figures, formulas/math, and reference lists are removed
(`strip_non_prose_xml` in `code/stage2_em_extraction.py`). This is why an independent
re-parse that does not strip non-prose may report a larger `_len` while `_em` still matches.

| Prefix | Section |
|---|---|
| `disc_` | Discussion — **the primary section** (`disc_em >= 1` is the primary endpoint) |
| `results_` | Results |
| `abstract_` | Abstract |
| `intro_` | Introduction |
| `methods_` | Methods |
| `conc_` | Conclusion (if present as a distinct section) |
| `ack_` | Acknowledgments (utility-section placebo) |
| `das_` | Data-availability statement (utility-section placebo) |

| Column | Type | Meaning |
|---|---|---|
| `<sec>_len` | int | Prose character count of the section (non-prose stripped). |
| `<sec>_em` | int | Number of em-dashes (U+2014) in that prose. |
| `has_disc` | 0/1 | 1 if a Discussion section was identified and `disc_em >= 1`. |

## Paper-level metadata

| Column | Type | Meaning |
|---|---|---|
| `first_author_cluster` | string | First-author identity key (ORCID where available, else a conservative name+initial+institution+country key) — the clustering unit for cluster-robust SE. |
| `country` | string | First-author country (from affiliations). |
| `category` | string | medRxiv subject category. |
| `is_covid` | 0/1 | COVID-related paper (used in sensitivity s3). |
| `n_authors` | int | Author count. |
| `orcid_used` | 0/1 | 1 if the first-author cluster key used an ORCID (vs the fallback key). |
| `parse_ok` | 0/1 | 1 if the XML parsed successfully. |
| `section_titles_json` | json | Raw section titles found, for audit. |

## Kobak excess-vocabulary flags  ⚠ see note

`kobak_abs_<word>` and `kobak_disc_<word>` = 1 if `<word>` occurs in the abstract /
Discussion respectively; `kobak_abs_any` / `kobak_disc_any` = 1 if any of the eight occur.
The eight words **in these frozen columns** are: delve, intricate, underscore, boast,
endeavor, showcase, underpinning, garner.

> **⚠ Provenance note.** These frozen columns hold the *originally extracted* word list.
> Two of them (`boast`, `underpinning`) were later found not to be on Kobak et al.'s
> published excess-vocabulary list. The **canonical** Kobak supporting analysis reported in
> the manuscript (composite OR 4.05 abstracts / 4.08 Discussion) uses a *corrected* objective
> top-8-by-frequency-ratio list (delve, showcase, meticulously, underscore, intricate,
> garner, groundbreaking, leverage), computed in a separate re-extraction
> (`results/kobak_topr8_FINAL_*`, `code/kobak_topr8_finalize.py`; see Deviations §4.6).
> **Do not recompute the headline Kobak figure from these CSV columns** — they are the
> superseded list. They are retained for audit/transparency only.

## Discussion edge-case flags

| Column | Type | Meaning |
|---|---|---|
| `disc_fused` | 0/1 | Discussion was a fused "Results and Discussion" section (handled per protocol). |
| `disc_range_only` | 0/1 | The only em-dash(es) occurred in numeric ranges; sensitivity s6 reclassifies these to `HasEm = 0`. |

## Reproduction pointers

- Canonical analysis: `code/stage2_analysis_v3_dualprefix.py` → `results/stage2_analysis_v3_dualprefix_*`.
- Date derivation: `code/derive_doi_dates.py`.
- Sensitivity `s1_overlap_exclusion` exclusion list: `data/processed/exploratory_overlap_dois.csv` (1,558 DOIs).
