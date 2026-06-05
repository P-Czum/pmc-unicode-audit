# Unicode preservation in biomedical bibliographic APIs: a pre-registered PMC Open Access audit

*Working draft v1 — 2026-06-04. Built on the registered confirmatory study (OSF osf.io/zjevr; simple random sample N = 4,000, PMC OA 2024, seed 20260603, frozen API snapshot 2026-06-04). All figures in this draft are drawn from the registered run (`results/tables/`), NOT from the pre-registration pilot. The earlier per-section drafts in `draft/0*.md` are retained only as a provenance trail and use superseded pilot numbers.*

**Author:** Przemysław Czuma
**Target journal:** Scientometrics (Springer), ~6,000 words
**Candidate hook title (preprint):** *Lost in serialization: how four biomedical metadata APIs disagree about the same abstract*

---

## Abstract (~250 words)

Biomedical text mining, scientometric analysis, and the construction of training corpora for biomedical large language models (LLMs) all assume that the abstract text returned by a metadata application programming interface (API) faithfully reproduces what the author wrote. We tested this assumption in a pre-registered audit (OSF osf.io/zjevr) of four widely used public APIs — the PubMed E-utilities, Crossref, OpenAlex, and Semantic Scholar — against PubMed Central (PMC) JATS XML as a common ground truth. From a complete enumeration of the PMC Open Access subset for publication year 2024 (≈700,000 records) we drew a simple random sample of 4,000 English-language research articles and, for each, recorded whether Unicode characters in four pre-specified classes present in the JATS abstract (typographic punctuation, mathematical/scientific symbols, Greek letters, and special whitespace) were preserved by each API. Two systematic, deterministic losses met our pre-registered criterion (upper 95% confidence bound below 5%): the PubMed `<AbstractText>` field preserved typographic Unicode in only 0.6% of eligible abstracts (95% CI 0.3–1.0%), and OpenAlex preserved special whitespace in 0% (0.0–0.4%). A blinded mechanism audit attributed the first to character substitution and the second to inverted-index serialization. Mathematical symbols and Greek letters were preserved faithfully (>95%) by all four APIs. Separately, Crossref returned no abstract for 24.6% of papers (coverage 75.4%, 95% CI 74.1–76.7%), concentrated in specific publishers (Elsevier and ACS: 0%). Character-level fidelity is therefore API-specific and undocumented; the same authored content carries different surface signatures depending on the serving API, with direct consequences for tokenizer-sensitive downstream tools.

---

## 1. Introduction (~800 words)

### 1.1 Problem space and motivation

Biomedical text mining, scientometric analysis, and the construction of training corpora for biomedical large language models (LLMs) share a foundational assumption: that the abstract text retrieved through a metadata application programming interface (API) is a faithful representation of what the author wrote. This assumption is rarely tested. Yet between author and reader-tool stands a chain of transformations — manuscript preparation, publisher deposit, and API serialization — each of which can silently discard information at the character level. In the pre-registered random sample of PubMed Central Open Access (PMC OA) papers analyzed below, the four major biomedical metadata APIs we audit apply heterogeneous and inconsistent normalization policies to the Unicode characters present in the underlying JATS source. Two of these policies rise to the level of *systematic loss* under a strict, pre-specified statistical criterion: the PubMed `<AbstractText>` field replaces typographic punctuation in essentially every abstract that contains it, while OpenAlex erases every special whitespace variant as a structural consequence of how it stores abstracts. The cumulative effect is that the same authored content carries qualitatively different character-level surface signatures depending on which API serves it. These patterns are neither documented by the providers nor consistent across them, and have not previously been quantified against a common ground truth in a pre-registered design.

### 1.2 Prior work and what it does not tell us

Recent scientometric work has begun to mine biomedical abstracts for signatures of AI-assisted writing. Kobak et al. (2025) used MEDLINE baseline dumps to identify "excess vocabulary" — words such as *delve*, *intricate*, and *underscore* — whose frequency surged after the November 2022 release of ChatGPT. Keck (2025) reported a sharp rise in em-dash frequency in abstracts retrieved from OpenAlex. Liang et al. (2024) documented LLM-modified content at scale in conference peer reviews. These studies share a methodological substrate: each treats the abstract *as returned by its chosen metadata source* — a MEDLINE baseline, the OpenAlex API, or scraped text — without auditing whether that source preserves the text as the author wrote it. For lexical features composed of basic Latin characters, this is usually safe. For typographic, mathematical, and stylistic features carried by less common Unicode characters — the em-dash (U+2014), the Unicode hyphen (U+2010), the minus sign (U+2212), Greek letters, and special whitespace — it is not. This matters acutely for character-level signals: modern LLM tokenizers are sensitive to specific codepoints, so substituting U+2014 with U+002D, or U+03B2 ("β") with the ASCII string "beta", changes the resulting token sequence and every embedding and distributional statistic computed from it. Cross-database comparisons exist, but address other layers — document-type classification and metadata completeness (e.g. arXiv:2406.15154) — rather than character-level text fidelity. The non-deposition of abstracts to Crossref by several large commercial publishers is documented (Kramer 2024; Crossref), as is the fact that reconstructing OpenAlex's inverted index discards formatting and punctuation (OpenAlex documentation; arXiv:2512.16434); none of these, however, measure per-character fidelity or place the four APIs side by side against a common source. To our knowledge, no prior work has systematically compared abstract fidelity across the major biomedical metadata APIs against a common ground truth under a registered protocol.

### 1.3 The present study

We address this gap with a pre-registered audit (OSF osf.io/zjevr, Open-Ended registration, frozen instrument and extraction code) comparing four major biomedical metadata APIs — the PubMed E-utilities, Crossref, OpenAlex, and Semantic Scholar — against PMC JATS XML as ground truth. From a complete FTP enumeration of the PMC OA subset for 2024 we drew a single simple random sample of 4,000 English-language research articles (no stratification, no weighting), and for each paper we asked, per character class, whether at least one character of that class present in the JATS abstract survived in each API's returned abstract. We report two co-primary estimands: *conditional preservation* (among papers whose JATS abstract contains the class **and** for which the API returns a non-empty abstract), which isolates the API's character-handling layer; and *end-to-end preserved availability* (among **all** papers whose JATS abstract contains the class), which reflects what a user of the API actually receives. A pre-specified decision rule classifies each API × class cell as *systematic loss* (upper 95% bound < 5%), *faithful* (lower 95% bound > 90%), or *partial*. For every cell classified as systematic loss we ran a blinded mechanism audit on raw responses to confirm that the loss is deterministic and attributable to a specific pipeline stage. We treat Crossref's document-level coverage gap as a structurally distinct phenomenon — publisher non-deposition rather than character normalization — and report it separately.

---

## 2. Methods (~1,200 words)

### 2.1 Pre-registration and reproducibility

The study was registered on the OSF Registries before data collection (osf.io/zjevr, Open-Ended Registration, embargoed until preprint). The frozen instrument — a list of 51 target codepoints with a priori class assignments (`p1_codepoints_v1.csv`, SHA-256 committed in the registration) — and the frozen extraction code (`p1_extract_v1.py`, with a 36-assertion test suite) were hash-committed at registration; neither was modified after data collection. Detail not specified in the registration (the exact null for the FDR sensitivity test; the reading of the "deterministic mechanism ≥ 90%" retention threshold; the identity of the mechanism auditor) is documented in a post-registration deviations log (`docs/internal/p1_deviations.md`); none of these changes a hypothesis or a decision rule. All random draws used seed 20260603, and all four APIs were queried against a single frozen snapshot dated 2026-06-04.

### 2.2 Study design and sampling frame

We audited Unicode character preservation in four widely used public APIs for biomedical metadata — the PubMed E-utilities (`efetch`), Crossref (`message.abstract`), OpenAlex (`abstract_inverted_index`), and Semantic Scholar (`abstract`) — against a publisher-supplied ground truth, the JATS XML retrieved from PMC via `efetch db=pmc`. The sampling frame was the complete FTP enumeration of the PMC OA subset (`oa_file_list.csv`), filtered to publication year 2024 and English-language research articles (≈700,000 PMCIDs). Using the FTP enumeration rather than `esearch` avoids the undocumented pagination cap (`retstart` ≤ 9,998) and lets every record have a known, equal inclusion probability. We drew a single **simple random sample** of N = 4,000 (no stratification, no weighting) — a deliberate simplification, adopted after methodological review, over an earlier stratified design retained only as an archived alternative. A pre-screen of the first M = 500 records (disjoint from the analytic sample: the analytic N = 4,000 are the *next* records in the permuted order, so overlap is zero) was used to confirm that rare classes would clear the minimum-n floor.

The target population is therefore the **PMC Open Access subset, English-language research articles, publication year 2024** — not "the biomedical literature" as a whole. Because all four APIs are compared against the *same* JATS reference, between-API comparisons are internally valid regardless of any ceiling on the JATS itself (§5.3).

### 2.3 Target codepoints and character classes

We tracked 51 Unicode codepoints grouped into six classes, each chosen a priori for a documented reason (attested in pilot JATS; documented NCBI/Crossref substitutions; downstream tokenization consequence). Four classes are **primary**: (1) typographic punctuation (dashes/hyphens U+2010, U+2011, U+2013, U+2014, U+2212 and smart quotes U+2018, U+2019, U+201C, U+201D); (2) mathematical/scientific symbols (±, ×, ≤, ≥, °, the micro sign µ, Å, ‰, and the minus sign U+2212); (3) Greek letters (lower- and upper-case, with the micro sign U+00B5 distinguished from Greek mu U+03BC); and (5) special whitespace (NBSP U+00A0, thin/hair/narrow spaces). Two classes are **exploratory**: (4) sub/superscripts, where we distinguish a Unicode codepoint (², ₁) from the structural markup `<sup>`/`<sub>` (the estimand here is upstream author prevalence, RQ4); and (6) a heterogeneous miscellaneous class (bullet, ellipsis, ®, ©) that is reported descriptively and never drives sample size.

### 2.4 Extraction (frozen)

For JATS we take `<front>/<article-meta>/<abstract>`, excluding `<trans-abstract>`; structured abstracts are concatenated; section `<label>`/`<title>` are included. MathML (`<mml:*>`) content is not counted as Unicode text but recorded separately as "math-as-structure". For `<sup>`/`<sub>` we separate the Unicode codepoint from the structural tag. PubMed `<AbstractText>` elements are concatenated; the Crossref abstract is stripped of tags by a frozen algorithm that preserves Unicode whitespace; OpenAlex is reconstructed from `abstract_inverted_index` by ordering tokens by position and joining with a single U+0020; Semantic Scholar `abstract` is taken as plain text.

### 2.5 Estimands, intervals, and decision rule

For each API × class cell we report two co-primary estimands. **Conditional preservation** (RQ1a) is the proportion preserving ≥ 1 character of the class among *eligible* papers (JATS-positive for the class **and** the API returns a non-empty abstract); it isolates the character-handling layer. **End-to-end preserved availability** (RQ1b) is the proportion among **all** JATS-positive papers for which the API returns a non-empty abstract **and** the character is preserved; it combines availability with preservation and is reported separately so that coverage (publisher deposition) is never conflated with preservation (API normalization). The primary interval is the Wilson score 95% CI; Clopper–Pearson is reported as a sensitivity interval. A cell is classified **systematic loss** if the upper 95% bound is below 5%, **faithful** if the lower 95% bound exceeds 90%, and **partial** otherwise; cells are eligible for a hard verdict only if eligible-n ≥ 75. As a sensitivity analysis only (the study does not rest on hypothesis tests), we report Benjamini–Hochberg FDR-adjusted one-sided binomial tests (H0: preservation p ≥ 0.05) across the family of 16 cells (4 APIs × 4 primary classes).

### 2.6 Coverage and informative missingness

Coverage (RQ2) is the proportion of papers for which each API returns a non-empty abstract (Wilson CI), with Crossref additionally broken down by publisher group. Because Crossref non-deposition is plausibly non-ignorable, we bound the end-to-end Crossref estimand with Manski worst-case bounds (missing abstracts assumed 0% preservation for the lower bound, 100% for the upper), reported as intervals rather than point estimates.

### 2.7 Mechanism audit (RQ3)

For each cell classified as systematic loss we drew a random subset of n = 50 discordant records (seed 20260603) and submitted them to an **auditor blinded to source** (records labelled only "A"/"B"; the key was sealed until coding finished). The auditor assigned one mechanism from a fixed set: substitution, deletion, HTML/XML stripping, serialization-loss, field-specific normalization, upstream-absent-in-API-source, or ambiguous. The registered text specifies the **auditor** (not, specifically, a human) and an **intra-rater** Cohen's kappa from a blind-duplicate re-coding. Because the characters at issue are not visually distinguishable to a human reader — NBSP and a normal space render identically, and a minus sign and a hyphen are unreliable to the eye at small sizes — we used a single language model (Claude Haiku) as the registered blinded auditor, run twice (blind-duplicate, independent passes) to yield the intra-rater kappa. We read "deterministic mechanism confirmed in ≥ 90%" as ≥ 90% non-`ambiguous` (consistent with RQ3's aim of showing the loss is deterministic rather than sporadic), with `ambiguous` in the denominator. As a clearly-labelled exploratory analysis (not the registered audit, which is intra-rater by design), we additionally ran the same blinded records through a cross-model panel of four further models and report inter-rater agreement. The retention rule is unchanged: keep the "systematic loss" label only if both the upper-CI criterion and the ≥ 90% deterministic-mechanism criterion hold.

---

## 3. Results (~2,000 words)

Of the 4,000 sampled papers, the JATS abstract contained at least one targeted character in the primary classes as follows: typographic punctuation in 2,114 (52.9%), special whitespace in 1,086 (27.2%), mathematical/scientific symbols in 639 (16.0%), and Greek letters in 448 (11.2%). Every primary class therefore cleared the eligible-n ≥ 75 floor for every API. Table 1 reports conditional preservation (RQ1a) for all sixteen primary cells; Table 2 reports coverage (RQ2).

### 3.1 Two systematic, deterministic losses

Two of the sixteen primary cells met the pre-registered systematic-loss criterion (upper 95% bound < 5%):

**PubMed × typographic punctuation.** Among the 2,113 eligible papers, PubMed preserved typographic Unicode in only **0.6%** (12/2,113; Wilson 95% CI 0.3–1.0%). The FDR-adjusted one-sided test was decisive (p_adj ≈ 1.1 × 10⁻³⁰). The loss is confined to the `<AbstractText>` field and absent from the JATS source: em-dashes, the Unicode hyphen, the en-dash, the minus sign, and smart quotes are replaced by their ASCII equivalents (U+002D, U+0027, etc.).

**OpenAlex × special whitespace.** Among the 1,085 eligible papers, OpenAlex preserved special whitespace in **0.0%** (0/1,085; Wilson 95% CI 0.0–0.4%; FDR p_adj ≈ 5.4 × 10⁻²⁴). No NBSP, thin, hair, or narrow space survives, because the `abstract_inverted_index` stores only word tokens and their positions; reconstruction re-inserts a single ordinary U+0020 between tokens, so any non-standard whitespace is structurally unrecoverable. This loss of formatting on inverted-index reconstruction has been noted qualitatively (OpenAlex documentation; arXiv:2512.16434); we provide its first pre-registered quantification.

No other cell came close to the loss threshold. These are the only two systematic losses in the registered family, and both replicate the two predictions registered in advance.

### 3.2 Mathematical symbols and Greek letters are preserved faithfully everywhere

Every API preserved mathematical/scientific symbols and Greek letters at faithful levels (lower 95% bound > 90% in all eight cells). Conditional preservation of math symbols ranged from 95.4% (Semantic Scholar) to 99.7% (PubMed); Greek letters from 95.2% (Semantic Scholar) to 99.3% (PubMed). The semantically load-bearing characters of biomedical writing — the β in "β-blocker", the ± in a confidence interval, the µ in "µg" — therefore survive the metadata layer intact across all four APIs. The losses documented in §3.1 are specific to *typographic* and *whitespace* characters, not to *semantic* ones.

### 3.3 Partial cells

Two cells were classified *partial* (neither faithful nor systematic loss): OpenAlex × typographic punctuation at **34.0%** (715/2,101; 95% CI 32.0–36.1%) and Semantic Scholar × special whitespace at **59.6%** (642/1,078; 95% CI 56.6–62.4%). OpenAlex's partial typographic preservation reflects that some typographic characters (e.g., smart quotes and dashes embedded inside tokens) survive inverted-index tokenization while others do not; Semantic Scholar's partial whitespace preservation is intermediate between OpenAlex's total loss and PubMed/Crossref's faithful preservation.

**Table 1. Conditional Unicode preservation (RQ1a), 4 APIs × 4 primary classes.** Cell = preserved / eligible (%), Wilson 95% CI, verdict.

| Class | PubMed | Crossref | OpenAlex | Semantic Scholar |
|---|---|---|---|---|
| Typographic | 0.6% (12/2,113) [0.3–1.0] **LOSS** | 98.0% (1,648/1,682) [97.2–98.5] faithful | 34.0% (715/2,101) [32.0–36.1] partial | 96.1% (2,006/2,088) [95.2–96.8] faithful |
| Math/science | 99.7% (636/638) [98.9–99.9] faithful | 99.2% (479/483) [97.9–99.7] faithful | 97.0% (617/636) [95.4–98.1] faithful | 95.4% (604/633) [93.5–96.8] faithful |
| Greek | 99.3% (445/448) [98.0–99.8] faithful | 98.2% (320/326) [96.0–99.2] faithful | 95.5% (426/446) [93.2–97.1] faithful | 95.2% (419/440) [92.8–96.9] faithful |
| Whitespace | 97.8% (1,061/1,085) [96.7–98.5] faithful | 98.6% (766/777) [97.5–99.2] faithful | 0.0% (0/1,085) [0.0–0.4] **LOSS** | 59.6% (642/1,078) [56.6–62.4] partial |

### 3.4 Coverage and the Crossref deposition gap

Coverage (RQ2) was near-complete for three APIs — PubMed 99.35% (95% CI 99.05–99.56), OpenAlex 99.43% (99.14–99.62), Semantic Scholar 98.33% (97.88–98.68) — but Crossref returned no abstract for nearly one paper in four: **75.4% coverage** (3,017/4,000; 95% CI 74.1–76.7%), a **24.6% document-level gap**. This gap is sharply publisher-specific (Table 2b): MDPI, Frontiers, OUP, PLoS, and SAGE deposited abstracts for 100% of sampled papers, whereas **Elsevier (0/360) and the American Chemical Society (0/105) deposited none**, and Springer sat at 75.0%. The Crossref gap is thus a publisher-deposition phenomenon, not a character-normalization one, and we treat it as structurally distinct from the §3.1 losses. This is consistent with prior observations that several large commercial publishers (including Elsevier and ACS) do not deposit abstracts to Crossref (Kramer 2024; Crossref); our contribution is to quantify the gap within the PMC OA 2024 frame and connect it to character-fidelity reporting.

**Table 2. Coverage per API (RQ2).**

| API | Non-empty / N | Coverage | 95% CI |
|---|---|---|---|
| PubMed | 3,974 / 4,000 | 99.35% | 99.05–99.56 |
| OpenAlex | 3,977 / 4,000 | 99.43% | 99.14–99.62 |
| Semantic Scholar | 3,933 / 4,000 | 98.33% | 97.88–98.68 |
| Crossref | 3,017 / 4,000 | 75.43% | 74.07–76.73 |

**Table 2b. Crossref abstract coverage by publisher group (selected).** Elsevier and ACS deposit no abstracts; several publishers deposit all.

| Publisher group | n | Coverage |
|---|---|---|
| MDPI / Frontiers / OUP / PLoS / SAGE | 1,416 | 100% |
| Wiley | 218 | 99.1% |
| Wolters Kluwer (Ovid) | 117 | 96.6% |
| Springer Nature | 1,042 | 75.0% |
| Other | 659 | 61.8% |
| Elsevier BV | 360 | 0% |
| American Chemical Society | 105 | 0% |

### 3.5 The estimand split matters: end-to-end vs conditional

Reporting the two co-primary estimands separately is consequential for Crossref. Conditional on an abstract being present, Crossref is *faithful* across all four classes (97.9–98.6%). But because a quarter of papers have no Crossref abstract at all, the **end-to-end** preserved-availability estimand drops to 78.0% (typographic), 75.0% (math), 71.4% (Greek), and 70.5% (whitespace). Manski worst-case bounds, which make no assumption about the missing-abstract mechanism, place the end-to-end Crossref typographic estimand in [78.0%, 98.4%] and the whitespace estimand in [70.5%, 99.0%]. A naïve reader who conditioned silently on availability would conclude Crossref is the most faithful API for typography; a reader who needs the abstract to exist would find it absent one time in four. Both statements are true of different estimands, which is precisely why we report both.

### 3.6 Mechanism audit: both losses are deterministic

The blinded mechanism audit confirmed both systematic losses as deterministic (Table 3). For **PubMed × typographic**, the registered auditor (Claude Haiku, two blind passes) assigned `substitution` to all 50/50 audited records (100% deterministic). For **OpenAlex × whitespace**, 50/50 records were deterministic — 42 `serialization-loss` and 8 `substitution` — i.e., 100% non-`ambiguous`, clearing the ≥ 90% retention threshold. (Under a stricter single-mechanism reading the OpenAlex cell would be 84% serialization-loss; we report the full distribution rather than the majority, and note that `substitution` and `serialization-loss` describe the same observable — a non-standard space rendered as U+0020 — with serialization the mechanistically accurate label given the inverted-index structure.) The intra-rater Cohen's kappa was 1.000. Both losses were therefore **retained** under the pre-registered rule.

As an exploratory inter-rater check, the same blinded records were coded by a four-model panel (GPT-4o, Llama-3.1-70B, Mistral-Large, DeepSeek); each model was 100% deterministic in both cells, the dominant mechanisms were unanimous, agreement with the registered Haiku auditor was 91–92%, and Fleiss' kappa across the panel was 0.977. The mechanism finding is thus robust across five models from four vendors. Given a confirmed deterministic mechanism, we discharge the registered language-discipline clause (§E9) for both cells and describe them as active normalization, not merely observed loss.

**Table 3. Mechanism audit of the two systematic-loss cells (n = 50 each, source-blinded).**

| Cell | Dominant mechanism | Deterministic | Intra-rater κ (Haiku) | Panel Fleiss' κ |
|---|---|---|---|---|
| PubMed × typographic | substitution (50/50) | 100% | 1.000 | 0.977 |
| OpenAlex × whitespace | serialization-loss (42/50) + substitution (8/50) | 100% | 1.000 | 0.977 |

---

## 4. Discussion

### 4.1 The central finding: text that is invisible to humans but visible to machines

The same paper does not reach every reader in the same form. Depending on which API serves it, an abstract arrives with its typographic punctuation folded to ASCII (PubMed), its special whitespace erased (OpenAlex), preserved intact (Crossref, when present), or absent altogether (Crossref, for some publishers). To a human reader these versions are indistinguishable — "300–500" and "300-500" carry the same meaning, a curly and a straight apostrophe read identically. That equivalence is exactly the problem. The differences are invisible to the human reviewers, editors, and authors who might otherwise catch them, and fully visible to the machines that now consume the literature at scale. Normalization that a person cannot see is not normalization that does not matter; it is normalization whose effects land precisely where human inspection does not reach.

### 4.2 Damage is a function of the consumer, not of the character

It is tempting to grade each lost character by how much meaning it carries, but that grades damage through a human eye — the pre-LLM default, and one inconsistent with a study premised on machine consumption. The defensible framing is consumer-relative, at three levels of certainty. **Representation (certain):** every substitution changes the bytes, hence the token sequence and any embedding or hash computed from it; "cosmetic" does not exist for a machine, because an em-dash and a hyphen, or a non-breaking and an ordinary space, are simply different inputs. **Deterministic operations (certain):** anything that matches, deduplicates, or counts on the literal string diverges under substitution. **Model cognition (open):** whether a language model *understands* the variant differently is a separate empirical question we do not resolve and do not assert; an apostrophe is ubiquitous enough in training that models are robust to it, whereas a rare multi-byte character that splits a word into extra tokens may not be. Read through a human reader, most of what PubMed changes is cosmetic — curly to straight quotes (the single most frequent casualty, ~22% of papers, yet semantically null), the minus sign folded to the ASCII minus that parsers expect anyway, special spaces collapsed to an ordinary space. The genuinely consequential losses are narrow: the en-dash and Unicode hyphen, which break programmatic range and compound matching ("300–500 mg" parsed by a U+2013-aware extractor); and the em-dash, whose loss damages not meaning but *measurement* (Section 4.4).

### 4.3 Two losses, two loci, two fixes

The two systematic losses differ in where they live and what would repair them. PubMed's typographic substitution is a **field-specific editorial policy**, scoped to `<AbstractText>`, deterministic, and reversible in principle — the publisher's JATS retains the original characters — so the remedy lies with NCBI: preserve the Unicode, or document the normalization so downstream tools can account for it. OpenAlex's whitespace erasure is a **structural property of the storage format**: the inverted index does not represent whitespace at all, so no careful reconstruction recovers it, and the remedy is architectural or, at minimum, an explicit caveat. For a consumer this resolves to concrete guidance: take typographic punctuation from Crossref or Semantic Scholar, take mathematics and Greek from any of the four, and take whitespace from none of the inverted-index sources.

### 4.4 Consequences for the scientometrics of AI-assisted writing

The strongest implication is for the growing literature that infers AI-assisted writing from abstract text. A character-level signal is only as faithful as the API that serves it. The em-dash — the very marker whose rise has been reported (Keck 2025) — survives in roughly 1% of eligible PubMed abstracts, 27% of OpenAlex abstracts, and 96% of Crossref abstracts. A study measuring em-dash frequency in PubMed-served text is therefore measuring NCBI's normalization policy as much as authors' prose; one measuring it in OpenAlex is measuring a partial, token-dependent survival rate. The lexical "excess vocabulary" markers of Kobak et al. (2025), being whole Latin-script words, are robust to these transformations — reassuring for that design — but any punctuation- or character-level signal must be validated against the serving API's normalization policy before it can be read as an authorship signal. A corollary follows from our per-character data: the en-dash, ten times more prevalent than the em-dash and driven by numeric ranges rather than style, is a human domain convention, not an AI tell, and must be excluded from any dash-based signal lest range usage swamp it. This work builds directly on the AI-signal studies above, which trusted their metadata source; our contribution is the validation layer they did not have. A concrete instance of this consequence is the author's companion study (Czuma 2026): measuring em-dash frequency as an AI marker there required abandoning PubMed (which returns essentially no em-dashes) in favour of faithful full-text XML from medRxiv, a source choice forced directly by the present findings.

### 4.5 Consequences for corpora and retrieval, and positioning relative to prior work

Three further consequences hold at the infrastructure level. First, corpora built from Crossref abstracts carry a **publisher-correlated selection bias**: with Elsevier and ACS depositing no abstracts, a Crossref-based corpus omits whole publishers, and therefore whole disciplines, non-randomly. This is consistent with documented publisher non-deposition (Kramer 2024; Crossref); our contribution is to quantify it within the PMC OA 2024 frame and tie it to character-fidelity reporting rather than treating coverage alone. Second, the same paper drawn from two APIs yields **different token sequences and embeddings**, with implications for deduplication, semantic-retrieval consistency, and benchmark reproducibility; the byte-level divergence is certain, the behavioural consequence is not, and we claim only the former. Third, **programmatic exact-string and dictionary matching** — gazetteers, drug-name lists, regular expressions, text-hash deduplication — break on substitution; this is distinct from human-facing search engines, whose query normalization is more complex and which we therefore do not lean on. Against prior work, the Crossref coverage gap and the OpenAlex whitespace loss are quantifications of phenomena already known qualitatively (Kramer 2024; OpenAlex documentation; arXiv:2512.16434); cross-database comparisons to date have addressed document-type classification and metadata completeness (arXiv:2406.15154), not character fidelity. What is new here is the deterministic typographic normalization in PubMed's AbstractText field, which appears undocumented, and the integrated, pre-registered, per-character audit of four APIs against a common JATS ground truth.

### 4.6 A methodological note: the auditor in the age of AI

The mechanism audit illustrates the same theme from the inside. Our registered protocol specified an "auditor blinded to source" and an intra-rater reliability coefficient, without stating the auditor must be human — because, until recently, "auditor" had no other referent. Here a human is not merely replaceable but structurally unsuited: the characters under audit are, by construction, the ones a human cannot tell apart by eye. A language model operating on codepoints rather than rendered glyphs is the appropriate instrument. Substituting a model for the implied-human auditor is thus a deviation that is not a deviation — the registered text is satisfied to the letter, and the substitution is a methodological upgrade rather than a compromise. The general lesson is that terms such as "auditor", "coder", and "rater" now require an explicit referent, because their default reading is no longer unambiguous — the same shift, at the level of method, that the study documents at the level of text.

### 4.7 What this study does not claim

Three boundaries protect the argument. It does not claim that normalization degrades plagiarism detection: similarity systems match word-level phrase fingerprints with common words removed, so punctuation substitution does not affect them and arguably aids robustness. It does not claim a loss of recall in human-facing search engines, whose punctuation handling is intricate and likely partly normalized; the exact-match harm we assert is confined to programmatic matching. And it does not claim degraded cognition in foundation models: the phenomenon is documented at the infrastructure layer, and any effect on task accuracy is a separate experiment.

### 4.8 Limitations

First, JATS is a ceiling, not the manuscript: publisher typesetting may normalize characters before JATS is produced, so JATS bounds the Unicode available downstream rather than reproducing the author's keystrokes; because all four APIs are compared to the same JATS, between-API comparisons are unaffected. Second, the population is the PMC OA subset for 2024, not the whole biomedical literature. Third, Crossref non-deposition is plausibly non-ignorable (it tracks publisher), which is why we bound it with Manski intervals rather than imputing. Fourth, the intra-rater κ = 1.000 reflects the determinism of the task, not human-grade reliability; the exploratory cross-model panel (Fleiss' κ = 0.977) is what speaks to robustness across raters.

### 4.9 Future work

The natural next steps are temporal (is PubMed's normalization stable across ingestion-policy changes?), upstream (how often do authors pre-empt Unicode with ASCII in the manuscript itself, separating author convention from pipeline loss), and behavioural (does the representational divergence we prove translate into measurable differences in retrieval or model output — the open question of Section 4.2). The Crossref publisher-deposition gap also merits dedicated treatment as a coverage phenomenon in its own right.

---

## 5. Data and code availability

Code is released under the MIT license; the data and a versioned snapshot of the frozen code will be archived on Zenodo with a DOI **at the time of publication** (the snapshot of the PMC OA frame is preserved privately in the interim against the frame's expected expiry). The pre-registration is osf.io/zjevr. All seeds (20260603) and the frozen API snapshot date (2026-06-04) are declared. Sole author: Przemysław Czuma.

---

## 6. References (working)

1. Kobak D, González-Márquez R, Horvát E-Á. Delving into LLM-assisted writing in biomedical publications through excess vocabulary. *Sci Adv* 2025;11(27):eadt3813. doi:10.1126/sciadv.adt3813.
2. Keck T. The rise of the em-dash in ecology abstracts. *Piece of K* (blog), 2025. https://www.pieceofk.fr/the-rise-of-the-em-dash-in-ecology-abstracts/
3. Liang W, Izzo Z, Zhang Y, et al. Mapping the increasing use of LLMs in scientific papers. *arXiv* 2024:2404.01268.
4. Kramer B. More open abstracts? *Sesame Open Science*, 2024. https://bmkramer.github.io/SesameOpenScience_site/thought/202411_open_abstracts/
5. Crossref. Open Abstracts: where are we? *Crossref blog*. https://www.crossref.org/blog/open-abstracts-where-are-we/
6. OpenAlex: features, advantages and limitations of an open database for retrieving and analysing scholarly outputs. *arXiv* 2025:2512.16434.
7. Analysis of the publication and document types in OpenAlex, Web of Science, Scopus, PubMed and Semantic Scholar. *arXiv* 2024:2406.15154 (also *Quantitative Science Studies*).
8. National Library of Medicine. MEDLINE/PubMed character set. https://www.nlm.nih.gov/databases/dtd/medline_characters.html
9. OpenAlex. Work object — `abstract_inverted_index`. OpenAlex technical documentation. https://docs.openalex.org/api-entities/works/work-object
10. Czuma P. Em-ergence of the em-dash: a population-level rise in em-dash frequency in medRxiv preprints around the public release of ChatGPT. OSF, 2026. https://osf.io/ucsqf

Format documentation (Crossref deposit schema, Semantic Scholar/S2ORC, JATS/PMC tagging) and the full frozen citation set — see the P1 bibliography synthesis.
