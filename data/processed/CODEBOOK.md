# CODEBOOK — P1: Unicode preservation in 2024 PMC Open Access bibliographic APIs

Per-(paper × source × codepoint) measurements of whether a Unicode character present in
the PMC JATS abstract survives in the abstract returned by four post-publication APIs.
Produced by `code/p1_fetch.py` from a frozen API snapshot (date **2026-06-04**), using the
frozen extractor `code/p1_extract_v1.py` and the frozen 51-codepoint instrument
`code/p1_codepoints_v1.csv`. Sampling: simple random sample **N = 4,000** PMC OA 2024
research articles, **seed = 20260603**. Pre-registration: OSF `osf.io/269b5`.

Sampling frame = PMC OA `oa_file_list.csv` (public PMC FTP), snapshot SHA-256
`83bef966a0490916c5864a5d2be883eac03b9afe1473144356f28cce049690d4`, pool size 709,947.

JATS is the **reference** ("ground truth, downstream"), not a "source": the four sources
(PubMed, Crossref, OpenAlex, Semantic Scholar) are each compared to the same JATS.

---

## `p1_matrix_long.csv` — primary analytic table (816,000 rows = 4,000 × 4 sources × 51 codepoints)

| Column | Type | Meaning |
|---|---|---|
| `pmcid` | string | PMC accession, e.g. `PMC11543223`. |
| `pmid` | string | PubMed ID (operat → NCBI ID Converter). **Empty** if unresolved → PubMed source non-eligible. |
| `doi` | string | DOI (JATS `<article-id>` → ID Converter). **Empty** if unresolved → DOI-keyed sources (Crossref/OpenAlex/S2) non-eligible. |
| `domain` | string | **Always empty — by design.** Domain subgrouping was exploratory and not computed in the confirmatory analysis; column retained for schema stability. |
| `publisher` | string | Publisher from Crossref `message.publisher`. Empty when Crossref returned nothing for the paper. |
| `source` | enum | API under evaluation: `pubmed` \| `crossref` \| `openalex` \| `s2`. (JATS reference is encoded via `jats_present`, not as a `source` row.) |
| `codepoint` | string | Unicode codepoint, hex form `U+XXXX` (one of the 51 in the frozen instrument). |
| `class_id` | int | Character class: `1`=typographic (dashes/quotes), `2`=math/science, `3`=Greek, `4`=sub/superscript, `5`=special whitespace, `6`=misc. |
| `role` | enum | `primary` (classes 1,2,3,5) or `exploratory` (classes 4,6). |
| `jats_present` | 0/1 | 1 iff the codepoint occurs ≥1× in the JATS (reference) abstract. **Constant across the four `source` rows** for a given (`pmcid`,`codepoint`). |
| `source_present` | 0/1 | 1 iff the codepoint occurs ≥1× in *this* source's returned abstract. 0 when the source is non-eligible. |
| `source_eligible` | 0/1 | 1 iff this source returned a non-empty abstract (after whitespace strip); 0 otherwise (empty / missing key / 404 / timeout / no ID). |

**Estimands** (see `code/p1_analyze.py`): RQ1a conditional = mean `source_present` among
rows with `jats_present=1 ∧ source_eligible=1`, per (class × source), paper-level (class
preserved iff any codepoint of the class present). RQ1b end-to-end = among `jats_present=1`,
fraction `source_eligible=1 ∧ source_present=1`. RQ2 coverage = mean `source_eligible`.

---

## `p1_coverage.csv` — coverage / non-eligibility catalog (16,000 rows = 4,000 × 4)

| Column | Type | Meaning |
|---|---|---|
| `pmcid` | string | PMC accession. |
| `source` | enum | `pubmed` \| `crossref` \| `openalex` \| `s2`. |
| `abstract_nonempty` | 0/1 | 1 = source returned a non-empty abstract (eligible). |
| `reason` | enum | `ok` \| `empty` \| `missing_key` \| `no_id` \| `404` \| `http_4xx` \| `timeout` \| `error`. |
| `publisher` | string | Crossref publisher (as above). |

---

## Other files

| File | Contents |
|---|---|
| `p1_sample.json` | The 4,000 sampled records (pmcid, pmid, doi, publisher), in walk order (seed 20260603, DISJOINT from the 500-paper pre-screen). |
| `p1_prescreen_result.json` | Pre-screen (D-1): 500 included, Greek prevalence 12.6% [10.0–15.8] → N=4000; operat SHA-256, snapshot date, pool size, list of 500 pre-screen PMCIDs. |
| `p1_subsup_structural.csv` | RQ4 (exploratory): per paper, structural `<sup>/<sub>` count vs Unicode sub/superscript (class 4) presence in JATS. |
| `p1_openalex_rawtoken.csv` | OpenAlex exploratory "two states": codepoint presence in raw inverted-index tokens vs in reconstructed text. |
| `p1_e6_worksheet.csv` | Mechanism-audit (RQ3) blind worksheet: 100 discordant records (50 source A / 50 source B), source label blinded to A/B. |
| `p1_e6_coding_t1.csv`, `p1_e6_coding_t2.csv` | LLM auditor codings (intra-rater, two blind passes; see `code/p1_e6_audit_llm.py`). |
| `p1_e6_panel_coding.csv` | Exploratory cross-model panel codings (inter-rater; `code/p1_e6_panel_llm.py`). |
| `p1_e6_key.json` | A/B → source mapping, **unsealed only after both audit passes** (audit-blindness evidence). A=pubmed, B=openalex. |

To reproduce: place `p1_matrix_long.csv` in `data/processed/` of the GitHub repo
(`github.com/P-Czum/pmc-unicode-audit`) and run `python code/p1_analyze.py`.
