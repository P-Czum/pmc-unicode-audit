# OSF Pre-Registration — P1 „Normalizacja"

**Title:** Unicode preservation in abstracts of 2024 PMC Open Access research articles across four post-publication bibliographic APIs: a pre-registered audit

**Author (sole):** Przemysław Czuma

**Date:** 2026-06-03 · **Based on:** methodology v3.2 (`docs/planning/p1_methodology_v3.md`) · **Type:** Prospective, pre-registered observational audit (registered BEFORE fresh data collection)

**Language note:** registration in English (public scientific document); project working notes in Polish.

---

## A. Study information

### A1. Background (brief)
Biomedical text mining, plagiarism detection, scientometrics, and LLM training corpora assume the abstract returned by a metadata API faithfully represents the source. Between author and reader-tool stand transformations (manuscript → publisher deposit → API serialization) that can silently discard Unicode characters. No prior study has systematically compared abstract Unicode fidelity across the major post-publication APIs against a common ground truth.

### A2. Research questions and pre-registered predictions
- **RQ1a (CO-PRIMARY, conditional preservation).** Among papers whose JATS abstract contains a given Unicode character class AND for which the API returns a non-empty abstract, what fraction preserve ≥1 character of that class? *Prediction:* PubMed shows systematic loss of typographic class (class 1); OpenAlex shows systematic loss of special whitespace (class 5); Crossref and Semantic Scholar preserve at high rates when an abstract is returned.
- **RQ1b (CO-PRIMARY, end-to-end preserved availability).** Among ALL JATS-positive papers, what fraction have a non-empty API abstract AND the character preserved? *Prediction:* Crossref end-to-end markedly below its conditional rate due to a coverage gap.
- **RQ2 (coverage / availability layer).** Fraction of papers with a non-empty abstract per API. *Prediction:* Crossref < other APIs; gap concentrated by publisher.
- **RQ3 (mechanistic).** For cells with systematic loss, is loss deterministic and attributable to a specific pipeline stage (field-level normalization vs serialization format)? *Prediction:* deterministic substitution/removal confirmable in raw responses.
- **RQ4 / exploratory (upstream).** How often do authors use Unicode sub/superscript codepoints vs structural `<sup>/<sub>` markup in the JATS source? *Prediction:* Unicode sub/superscripts rare (authors pre-empt with ASCII / structural markup).

## B. Design plan
Observational, cross-sectional audit of four public post-publication bibliographic APIs (PubMed E-utilities, Crossref, OpenAlex, Semantic Scholar) against PMC JATS XML as a common reference. No experimental manipulation. No blinding at the design level; source-blinding applies only to the mechanism audit (RQ3).

**Ground truth.** PMC JATS abstract = downstream reference text. *„JATS is treated as the downstream reference source, not as a reconstruction of the author's original manuscript."* Publisher typesetting may itself normalize (e.g., em→en); JATS is a ceiling on downstream Unicode, not the manuscript. All four APIs are compared to the SAME JATS source, so between-API comparisons remain internally valid.

## C. Sampling plan

### C1. Existing data
**No.** Data are collected prospectively AFTER registration. Pilot data from an earlier sample exist but are used ONLY to orient sample size; they are NOT used for primary inference.

### C2. Frame and inclusion criteria
- **Frame:** complete enumeration of the PMC OA subset via `oa_file_list.csv` (fresh FTP snapshot on the collection date), filtered to publication year 2024 (four-digit token in the Citation column). This bypasses the undocumented `esearch` `retstart` ≤ 9998 cap. Frame ≈ 700k PMCIDs before type/language filtering.
- **Inclusion (applied post-fetch, as a funnel):** (i) `article-type="research-article"` (PMC) — EXCLUDING review, case-report, editorial, letter, correction, erratum, retraction; (ii) English — JATS `<article xml:lang="en">` (authoritative), fallback MEDLINE `Language=eng`.

### C3. Sample size and rationale
- **N ≈ 4000**, simple random sample from the included frame; random seed = 20260603.
- No stratification, no weighting (SRS → sample proportion is an unbiased population estimator).
- **Rationale (deterministic):** "N=4000 ensures that even the rarest primary class (Greek, ~10% expected prevalence) in the API with the lowest expected coverage (Crossref, ~72%) yields an expected eligible denominator of ~288, comfortably exceeding the pre-specified floor of 150." Pilot prevalences (Greek 10%, Crossref 72%) are orienting estimates from a mixed-type pilot; the binding check is the pre-screen below.
- **Hard sample-size rule (D-1):** a random pre-screen of M=500 papers from the included frame is run BEFORE the main draw; if observed Greek prevalence < 9%, N=5000, otherwise N=4000. M and threshold are pre-registered.
- **Stopping rule:** fixed N; no optional stopping, no interim analyses.

## D. Variables (measured)
- Per (paper, codepoint, source): `JATS-present` and `source-present` (presence ≥1 occurrence). Class preserved (paper-level) if the source returns ≥1 codepoint of the class when JATS contains ≥1.
- **Instrument:** frozen list of 51 codepoints in 6 classes (`code/p1_codepoints_v1.csv`). **Primary classes (4):** 1 typographic dashes/quotes, 2 math/science, 3 Greek, 5 special whitespace. **Exploratory:** 4 sub/superscript (upstream prevalence, RQ4), 6 miscellaneous. Frozen decisions: U+2212 minus → class 1 (instrument continuity); micro sign U+00B5 ≠ Greek mu U+03BC (separate codepoints, counted separately).
- **Eligibility / non-eligible catalog:** a source is non-eligible (excluded from the conditional denominator) if it returns any of: empty string · whitespace-only after strip · HTTP 404 · missing abstract key · timeout after 4 retries. Eligible = non-empty after whitespace strip.
- **Auxiliary metrics:** structural `<sup>/<sub>` count (RQ4); OpenAlex two states (reconstructed text vs codepoint presence in raw inverted-index tokens).

## E. Analysis plan

### E1. Estimands (co-primary)
- **Conditional preservation:** population proportion among eligible papers (JATS-positive AND source non-empty).
- **End-to-end preserved availability:** population proportion among ALL JATS-positive papers (source non-empty AND preserved).
Reported separately to avoid conflating coverage (publisher deposition) with preservation (API normalization).

### E2. Confidence intervals
**Wilson score interval (without continuity correction) — PRIMARY** (better coverage for extreme proportions near 0/1; Clopper-Pearson is overly conservative and could artificially fail the thresholds at n~150). Clopper-Pearson (exact) reported as sensitivity. SRS → no weights.

### E3. Primary decision rule (applied to conditional)
- **systematic loss:** upper 95% CI < 5%
- **faithful preservation:** lower 95% CI > 90% (asymmetric — a property of CIs for extreme proportions, not threshold-bending; at n~150 the lower bound cannot reach 95% even at a true 98%)
- **partial / inconsistent:** otherwise
- Floor: eligible-n ≥ 75. A "systematic loss" label additionally requires mechanistic confirmation (E6).

### E4. Coverage layers
Layer 1 = availability (coverage per API, Wilson CI); Layer 2 = conditional preservation; Layer 3 = end-to-end. Crossref additionally reported as a publisher-deposition phenotype (coverage per publisher group) — exploratory.

### E5. Multiplicity
95% CIs for all pre-specified cells. **FDR-adjusted (Benjamini-Hochberg) classification reported as sensitivity only;** family = all RQ1a comparisons (4 APIs × 4 primary classes = 16 cells). Near-0/near-1 results make CIs sufficient; the study does not rest on 16 hypothesis tests.

### E6. Mechanism audit (RQ3)
For each cell classified as systematic loss: a random subset of n=50 discordant records (or all if <50), seed 20260603, auditor blinded to source. Mechanism categories: substitution / deletion / HTML-XML-stripping / serialization-loss / field-specific-normalization / upstream-absent-in-API-source / ambiguous. **Retention threshold:** keep the "systematic loss" label only if (1) upper 95% CI < 5% AND (2) a deterministic mechanism is confirmed in ≥90% of audited cases. `ambiguous` cases enter the denominator (conservative). Cohen's kappa reported for intra-rater agreement (blind-duplicate after a time gap; declared as intra- not inter-rater).

### E7. Crossref informative missingness
Crossref non-deposition is plausibly non-ignorable (pilot: misc-positive papers ~14% Crossref coverage vs ~72% overall). Reported conditionally on deposition, with sensitivity = Manski worst-case bounds (lower: missing abstracts assumed 0% preservation; upper: 100%), explicitly reported as intervals, plus MAR-within-publisher. We do not force eligible-n via oversampling.

### E8. Exploratory analyses (supplement)
Domain subgroup, publisher subgroup, sub/super Unicode-vs-structural, miscellaneous class, OpenAlex raw-token sensitivity, temporal-stability check (2021–2024, explicitly a policy-stability sensitivity check, NOT a population trend analysis).

### E9. Language discipline
Until RQ3 is resolved, results are described as "Unicode loss in the API-returned abstract relative to PMC JATS" (observation), not "the API normalizes" (a claim about locus).

## F. Extraction and acquisition (frozen)

### F1. Extraction pipeline (frozen code)
`code/p1_extract_v1.py` (tested by `code/test_p1_extract_v1.py`, 36/36 passing incl. determinism + pilot integration). Rules: JATS main `<abstract>` under `<article-meta>`, EXCLUDING `<trans-abstract>`; structured-abstract `<label>/<title>` INCLUDED; MathML `<mml:*>` NOT counted as text (recorded separately); `<sup>/<sub>` structural counted separately from Unicode codepoints; PubMed = concatenated `<AbstractText>`; Crossref = tag-strip preserving Unicode whitespace; OpenAlex = inverted-index reconstruction (sort by position, single-space join); Semantic Scholar = plain `abstract`.

### F2. Acquisition layer (rules pre-registered; fetcher run post-registration)
- **Endpoints:** JATS `efetch db=pmc`; PubMed `efetch db=pubmed&rettype=abstract` (requires PMID); Crossref `works/{DOI}`; OpenAlex `works/doi:{DOI}`; Semantic Scholar `paper/DOI:{DOI}?fields=abstract`.
- **ID resolution:** PMCID→PMID via NCBI ID Converter API; PMCID→DOI via PMC metadata / Crossref. **If a record has no PMID, the PubMed source is non-eligible; if no DOI, the DOI-keyed sources (Crossref, OpenAlex, Semantic Scholar) are non-eligible.** These non-eligibilities feed the funnel (E1: drop from conditional denominator; counted as failure for coverage RQ2; lower the numerator for end-to-end RQ1b).
- **Retrieval:** retry 4× exponential backoff; HTTP 4xx not retried; one frozen snapshot date; per-record manifest (timestamp, script version, config hash, input/output hash, NCBI key-prefix hash).
- The fetcher script itself is written on the collection day but MUST implement exactly these pre-registered rules.

## G. Reproducibility
Frozen API snapshot (single date); manifests with SHA-256 hashes. **Code on GitHub (MIT license); data and a versioned snapshot of the frozen code archived on Zenodo with a DOI.** Blind re-analysis (anti-anchoring) of the primary outcomes. All random seeds declared (20260603). Sole author: Przemysław Czuma.

**Release timing (embargo).** The OSF registration is embargoed until the preprint is posted. The registration, the GitHub repository, and the Zenodo deposit are made public SIMULTANEOUSLY with the preprint posting (same day as journal submission), per the open-reproducibility plan; until then the registration remains embargoed on OSF. **A GitHub repository and a Zenodo DOI are NOT prerequisites for this registration.** The analytic pipeline is frozen by (a) the 51-codepoint instrument, attached to this registration as `p1_codepoints_v1.csv`, and (b) the SHA-256 fingerprints in §I, which cryptographically bind the exact extraction code. GitHub (MIT) and Zenodo (DOI) are created only at preprint time to host the bytes publicly; the registration itself does not depend on them.

## H. Constraints and scope (anti-overclaiming)
The population is the PMC OA subset of 2024 English research articles — NOT the whole biomedical literature. JATS is a ceiling on downstream Unicode, not the author's manuscript. Findings concern post-publication bibliographic APIs.

## I. Frozen artifacts — SHA-256 fingerprints (cryptographic commitment)
A SHA-256 fingerprint is NOT a git commit: it is a cryptographic hash that binds the exact file content to this registration's timestamp. The codepoint instrument is additionally ATTACHED to this registration; the remaining files are fingerprinted here and released publicly (GitHub/Zenodo) at preprint, where anyone can verify byte-identity against these hashes. Any change requires a new version and re-registration.

| File | SHA-256 | bytes |
|---|---|---|
| `docs/planning/p1_methodology_v3.md` | `5e21b5cb49630bcdaaa17769f93b3dcbdd3afc0fd623ec83630ebfe642c273a0` | 14272 |
| `code/p1_codepoints_v1.csv` | `9c61249e4ec923913bfa77c91e3a7af98ca85ee0b4fddf408071d8ba8e6ad622` | 4715 |
| `docs/planning/p1_codepoint_list.md` | `b14aaba9cb0cff18b5d58a8a673d398404882231a485a09f49aa844374f76df3` | 2980 |
| `code/p1_extract_v1.py` | `709f643e08d70bf7483890961f2ac504f1ae6efea954f0ae4c5557f9f799211f` | 6805 |
| `code/test_p1_extract_v1.py` | `66c5356a2a2385239e2b2b685a75eee17dd0264b519fd853ec5243ebb91ac99a` | 5025 |

*End of pre-registration.*


---

## NOTE — what is frozen and how
The frozen 51-codepoint instrument is ATTACHED to this registration as `p1_codepoints_v1.csv` (columns: codepoint, char, unicode_name, class, role; 51 rows; SHA-256 in §I). The frozen extraction code (`p1_extract_v1.py`) and its test suite (`test_p1_extract_v1.py`) are frozen by SHA-256 fingerprint (§I) — a cryptographic commitment, not a git commit; the hash binds the exact file even though the bytes are hosted publicly later (GitHub/MIT, Zenodo/DOI) at preprint time. No GitHub repository or Zenodo DOI needs to exist to register.
