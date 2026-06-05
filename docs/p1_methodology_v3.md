# P1 „Normalizacja" — Metodologia v3.2 (SIMPLE & DEFENSIBLE, do pre-rejestracji OSF)

**Data:** 2026-06-03
**Status:** v3.2 — UPROSZCZENIE po trzeciej recenzji + uszczelnienia czwartej recenzji + domknięte decyzje operacyjne (audyt freeze-readiness C-1…C-4, D-1) („odchudź projekt"). Zastępuje stratyfikowany design v2.3 (`p1_methodology_v2.md` zostaje jako archiwum/alternatywa A). Do pre-rejestracji OSF przed świeżą zbiórką.
**Decyzja strategiczna (2026-06-03):** Droga B — **simple random sample + zwykłe proporcje z CI**, BEZ stratyfikacji domenowej i wag HT. Uzasadnienie: demote rzadkich klas (sub/super, misc) z primary unieważnił powód istnienia stratyfikacji; 4 klasy primary są dość częste, by SRS ~4000 dał ≥150 eligible/klasę/źródło.
**Zakres (bez zmian):** 4 post-publication API (PubMed, Crossref, OpenAlex, Semantic Scholar) vs JATS (PMC) jako reference. Preprinty WYCIĘTE. S4 (LLM dash) = supplement. Patrz memory p1_scope_2026_06_03.

**Dziennik:** v2 → v2.1 → v2.2 → v2.3 (stratyfikacja+HT) → v3.0 (Droga B: SRS, bez HT/map/tie-break) → v3.1 (rec.4: Wilson CI, twarda kalkulacja N, lejek mianowników, safeguard <50) → **v3.2 (decyzje operacyjne z audytu freeze-readiness: EN=JATS xml:lang, typ=research-article, label/title included, katalog non-eligible, twarda reguła n=pre-screen M=500).**

---

## 1. Pytanie główne

> Czy cztery główne API bibliograficzne (PubMed, Crossref, OpenAlex, Semantic Scholar) zachowują znaki Unicode obecne w abstraktach PMC JATS?

Czysty audyt infrastruktury: czy znaki istniejące w źródłowym abstrakcie przeżywają podróż przez najważniejsze API.

**RQ (pre-specyfikowane):**
- **RQ1a (CO-PRIMARY) conditional preservation** — wśród prac JATS-pozytywnych dla klasy, dla których API zwraca niepusty abstrakt: % zachowujących ≥1 znak klasy.
- **RQ1b (CO-PRIMARY) end-to-end preserved availability** — wśród WSZYSTKICH JATS-pozytywnych: % gdzie API zwraca niepusty abstrakt ∧ znak zachowany.
- **RQ2 (foundational layer) coverage** — % prac z niepustym abstraktem per API.
- **RQ3 (mechanistyczne)** — dla komórek near-zero: dominujący mechanizm straty (audyt).
- **Exploratory** (supplement): sub/super (Unicode vs znacznik), misc, domena, wydawca, OpenAlex raw-token, stabilność temporalna.

## 2. Populacja i operat

**Populacja:** PMC OA, artykuły typu **`research-article`** (PMC `article-type`; WYKLUCZAMY review/case-report/editorial/letter/correction/erratum/retraction), **anglojęzyczne** (JATS `<article xml:lang="en">`; fallback MEDLINE `Language=eng`), rok publikacji 2024. NIE „cała literatura biomedyczna" (§11).
**Operat:** pełna enumeracja PMC OA `oa_file_list.csv` (FTP, świeży snapshot), filtr rok 2024 (token w Citation). Article-type i język NIE są w pliku listy → stosowane jako **kryteria włączenia PO pobraniu JATS** (lejek: próba z operatu 2024 → fetch JATS → include jeśli research-article ∧ EN). Omija cap `esearch` (`retstart` ≤ 9998). ≈ 700 tys. PMCID (przed filtrem typ/język).

## 3. Próbkowanie — SIMPLE RANDOM SAMPLE

- **Simple random sample n ≈ 4 000** z operatu (seed losowania = 20260603), losowane spośród prac przechodzących filtr włączenia (research-article ∧ EN). **Twarda reguła n (D-1):** pre-screen losowych M=500 prac z operatu PRZED główną zbiórką; jeśli obserwowana prevalence greki <9% → N=5000, inaczej N=4000. M i próg pre-zarejestrowane. NIE komplikujemy designu stratyfikacją.
- **Bez stratyfikacji, bez wag HT.** SRS → odsetek z próby jest nieobciążonym estymatorem populacyjnym.
- **Uzasadnienie n:** prevalence pilot S2 (N=926) dla 4 klas primary: typo 51,2% · whitespace 22,7% · math 13,5% · **greka 10,0% (wiążąca)**. Przy wiążącym źródle Crossref (coverage 72,1%): greka-eligible ≈ 4000×0,10×0,72 ≈ **288 > 150 ✓** (math ≈389, whitespace ≈654, typo ogromne). Pre-specyfikowany cel **min eligible-n = 150/klasę/źródło**; floor 75. **Twarde uzasadnienie N do pre-rejestracji (deterministyczne):** *„N=4000 ensures that even the rarest primary class (Greek, ~10% expected prevalence) in the API with the lowest expected coverage (Crossref, ~72%) yields an expected eligible denominator of ~288, comfortably exceeding the pre-specified floor of 150."* Bump N=5000 wyzwalany twardą regułą pre-screen M=500 (greka <9%), patrz wyżej. **Uwaga:** prevalence pilotowe (greka 10%, Crossref 72%) pochodzą z S2 = próby MIESZANYCH typów, liczonej STARYM ekstraktorem (bez tytułów). Po decyzji „tylko research-article" + nowy ekstraktor liczby się zmienią (greka prawdopodobnie wyższa). Wiążący jest pre-screen M=500 na operacie research-article nowym `p1_extract_v1.py`, NIE liczby pilotowe.

## 4. Ground truth + extraction pipeline (PRE-REJESTROWANY)

PMC JATS abstract = reference text. Main text, jedno zdanie: *„JATS is treated as the downstream reference source, not as a reconstruction of the author's original manuscript."*

**Funkcja ekstrakcji (załącznik, zamrożony kod):** JATS `<front>/<article-meta>/<abstract>`, WYKLUCZAMY `<trans-abstract>`; structured-abstract konkatenowany **(label/title sekcji INCLUDED — część abstraktu, zamrożone: C-3)**; MathML `<mml:*>` NIE jako tekst Unicode (osobno „math-as-structure"); `<sup>/<sub>` — rozróżniamy codepoint Unicode vs znacznik strukturalny (metryka exploratory, §7). PubMed `<AbstractText>`; Crossref `message.abstract` (strip tagów — algorytm zamrożony); OpenAlex rekonstrukcja `abstract_inverted_index` (algorytm zamrożony, §6); Semantic Scholar `abstract`.

## 5. Klasy znaków

**4 klasy PRIMARY** (każda z a priori uzasadnieniem; lista zamrożona: `code/p1_codepoints_v1.csv` + nota `docs/planning/p1_codepoint_list.md`, 51 codepointów, 34 primary/17 exploratory):
1. **Typographic dashes/quotes** (U+2010,2011,2013,2014,2212; U+2018,2019,201C,201D).
2. **Mathematical/scientific** (±, ×, **≠ (U+2260)**, ≤, ≥, °, µ vs Greek mu U+03BC rozróżnione, Å, ‰). [U+2212 minus należy do klasy 1 — patrz `code/p1_codepoints_v1.csv`, źródło prawdy].
3. **Greek letters** (lowercase/uppercase).
4. **Special whitespace** (NBSP, thin/hair/narrow space).

**Exploratory (NIE primary):**
- **sub/super** → osobny wynik opisowy: „rzadkie jako Unicode, bo kodowane głównie strukturalnie" (RQ upstream; Unicode codepoint vs `<sup>/<sub>` znacznik).
- **misc** (bullet, ellipsis, ®, ©) → supplement; heterogeniczne, bez twardego werdyktu.

## 6. Akwizycja (paired retrieval, frozen snapshot)

5 endpointów per praca w jednym frozen snapshot:
- JATS `efetch db=pmc`; PubMed `efetch db=pubmed rettype=abstract`; Crossref `works/{DOI}`; OpenAlex `works/doi:{DOI}` (rekonstrukcja inverted_index: sort po pozycjach, multi-pozycyjne na każdej, join spacją; obecność codepointu raportowana w tekście zrekonstruowanym + w surowych tokenach JSON jako exploratory sensitivity); Semantic Scholar `paper/DOI:{DOI}?fields=abstract`.
- Retry 4× exp backoff; 4xx bez retry. **Source non-eligible (C-4, NIE wchodzi do mianownika conditional)** = którykolwiek z: empty string · whitespace-only po strip · HTTP 404 · brak klucza abstraktu w odpowiedzi · timeout po 4 retry. **Eligible** = abstrakt niepusty po strip whitespace. Manifest per pobranie (timestamp, wersja, hashe). API failures logowane (spójne z lejkiem §7).

## 7. Pomiar

Per (paper, codepoint, source): JATS-present i source-present. Klasa zachowana paper-level jeśli S zwraca ≥1 codepoint klasy gdy JATS ma ≥1.
- **Conditional (RQ1a):** mianownik = JATS-pozytywne ∧ źródło niepuste.
- **End-to-end (RQ1b):** mianownik = wszystkie JATS-pozytywne; licznik = niepuste ∧ zachowane.
- Exploratory: sub/super DWIE metryki (codepoint vs znacznik); OpenAlex dwa stany (tekst vs raw token).

**Lejek mianowników (funnel) — błąd/empty/404 API traktowany RÓŻNIE per RQ (flowchart w pre-rejestracji):**
- **RQ2 coverage:** praca z próby N, dla której API zwraca empty/404 → **failure, WCHODZI do mianownika** (obniża coverage).
- **RQ1a conditional:** ta sama praca **ODPADA z mianownika** (non-eligible — badamy tylko prace, które API zwróciło niepuste).
- **RQ1b end-to-end:** praca **ZOSTAJE w mianowniku** (wszystkie JATS-pozytywne), ale obniża licznik (znak nie dotarł końcem rury).
Pełny przepływ N=4000 → JATS-pozytywne per klasa → empty/404 per API → eligible/licznik per RQ raportowany jako diagram lejka.

## 8. Plan analizy

### 8.1 Primary (RQ1a + RQ1b)
Zwykły odsetek populacyjny per (klasa × API), OSOBNO conditional i end-to-end, z **95% CI Wilson score (bez korekty ciągłości) — PRIMARY**; Clopper-Pearson (exact) jako sensitivity. SRS → bez wag. *Uzasadnienie:* Clopper-Pearson jest hiper-konserwatywny na krańcach (near-0/near-1), realne pokrycie 98–99% → mógłby sztucznie „oblać" progi <5%/>90% przy n~150; Wilson ma lepsze właściwości pokrycia dla skrajnych proporcji (standard biostatystyczny). **Reguła decyzyjna (na granicach CI, stosowana do conditional):**
- **systematic loss**: górny 95% CI < **5%**
- **faithful preservation**: dolny 95% CI > **90%** (asymetria — wynik właściwości CI dla skrajnych proporcji, nie naginanie; przy n~150 dolny CI nie sięgnie 95% nawet przy 98%)
- **partial**: pomiędzy

Floor eligible-n ≥ 75. „Systematic loss" wymaga potwierdzenia mechanistycznego (§8.3). End-to-end raportowany równolegle (bez progu).

### 8.2 Coverage / availability (RQ2)
Odsetek prac z niepustym abstraktem per API, z Wilson/CP CI. **Layer 1 (coverage) → Layer 2 (conditional preservation) → Layer 3 (end-to-end)** = struktura wyników. Crossref publisher breakdown → exploratory/supplement.

### 8.3 Weryfikacja mechanizmu (RQ3) — tylko komórki near-zero
Dla komórek „systematic loss": audyt **n=50 discordant records** (seed 20260603), blinded co do źródła, by zidentyfikować dominujący mechanizm. **Jeśli komórka ma <50 discordant records, audytujemy wszystkie dostępne.** Kategorie (substitution/deletion/stripping/serialization/field-specific/upstream-absent/ambiguous) w supplemencie; `ambiguous`→mianownik (konserwatywnie); próg utrzymania etykiety ≥90%. Blind-duplicate na 50 → Cohen's Kappa intra-rater (jawnie intra, nie inter).

### 8.4 Wielokrotność porównań — LEKKO
Raportujemy design-/binomial 95% CI dla wszystkich pre-specyfikowanych komórek (16 = 4 API × 4 klasy primary). **Klasyfikacja FDR-adjusted (Benjamini-Hochberg) tylko jako sensitivity** — badanie NIE stoi na testowaniu 16 hipotez; wyniki near-0/near-1 czyni CI wystarczającymi.

### 8.5 Analizy exploratory (supplement)
Domena (subgroup), wydawca (subgroup + Crossref deposition phenotype), sub/super Unicode-vs-znacznik, misc, OpenAlex raw-token sensitivity, **stabilność temporalna** (mały sparowany check 2021–2024, jawnie „sensitivity, NOT trend"). Żaden nie obciąża narracji głównej.

### 8.6 Dyscyplina językowa
Do czasu RQ3: „Unicode loss in the API-returned abstract relative to PMC JATS" (obserwacja), NIE „API normalizuje" (locus dopiero po audycie). PubMed `db=pubmed` może mieć własną historię ingestu MEDLINE.

## 9. Pre-rejestracja i reprodukowalność

Na OSF PRZED świeżą zbiórką:
- Protokół + analysis plan (SRS, n, seed, klasy primary, reguła 5%/90%, eligibility, CI Clopper-Pearson).
- **Załączniki (uproszczone — bez map domenowych/megajournali/tie-break):** extraction pipeline (zamrożony kod), algorytm rekonstrukcji OpenAlex, lista 51 codepointów + uzasadnienia per klasa, spec mechanism audit + seed.
- Frozen snapshot API (jedna data), manifesty z hashami. **Kod na GitHub (licencja MIT); dane + zamrożony snapshot kodu zarchiwizowane na Zenodo z DOI.**
- **Timing release (embargo):** rejestracja OSF EMBARGOWANA do momentu publikacji preprintu; rejestracja + repo GitHub + depozyt Zenodo upubliczniane JEDNOCZEŚNIE z preprintem (same-day z submission do journala), zgodnie z planem open-reproducibility.
- Ślepa re-analiza (anti-anchoring, blind_compare jak L6). Seedy zadeklarowane (20260603).
- Single author: Przemysław Czuma.

## 10. Tabela parametrów (v3.0)

| Parametr | Wartość |
|---|---|
| Populacja | PMC OA 2024, EN, research articles |
| Próbkowanie | SIMPLE RANDOM, n≈4000 (→5000 jeśli greka cienka), seed 20260603 |
| Stratyfikacja / wagi | BRAK (SRS) — odsetek z próby = estymator populacyjny |
| API | PubMed, Crossref, OpenAlex, Semantic Scholar (vs JATS reference) |
| Klasy primary | typografia, math/science, greka, whitespace (4) |
| Klasy exploratory | sub/super (upstream), misc |
| Estymandy | conditional (RQ1a) + end-to-end (RQ1b) co-primary; coverage layer |
| CI | Wilson score bez korekty ciągłości (primary) / Clopper-Pearson (sensitivity); bez HT |
| Reguła loss/faithful | loss górny CI<5%, faithful dolny CI>90%, + audyt mechanizmu ≥90% (floor n≥75) |
| FDR | lekkie: CI primary; BH-adjusted jako sensitivity (rodzina=16 komórek) |
| Mechanism audit | tylko near-zero, n=50, seed, Cohen's Kappa intra-rater |
| Supplement | sub/super, misc, domena, wydawca, OpenAlex raw-token, temporal |

## 11. Zawężenie claimu (anti-overclaiming)
Tytuł: **„Unicode preservation in abstracts of 2024 PMC Open Access research articles across four post-publication bibliographic APIs"**. Populacja = PMC OA, nie cała literatura biomedyczna.

## 12. Status domknięcia (po audycie freeze-readiness)
- ✅ ROZSTRZYGNIĘTE 2026-06-03: CI=Wilson primary (CP sensitivity); EN=JATS xml:lang (fallback MEDLINE eng); typ=research-article (wyklucz review/case-report/editorial/letter/correction/erratum/retraction); label/title=included; katalog non-eligible (empty/whitespace-only/404/brak-klucza/timeout-po-retry); twarda reguła n=pre-screen M=500, greka<9%→N=5000.
- ✅ B-2 ZROBIONE: lista 51 codepointów (`code/p1_codepoints_v1.csv` + nota).
- ✅ B-1/B-3 ZROBIONE: zamrożony kod ekstrakcji `code/p1_extract_v1.py` + test `code/test_p1_extract_v1.py` (36/36 pass: determinizm, per-klasa, MathML/trans-abstract exclusion, integracja pilot). SHA-256 do manifestu.
- ⛔ POZOSTAJE: (a) dokument pre-rejestracji OSF (z hashami załączników); (b) **opisać w OSF-doc warstwę AKWIZYCJI** — rozwiązanie PMCID→PMID (NCBI ID converter) i PMCID→DOI, reguła „brak PMID/DOI → dane źródło non-eligible", endpointy §6, retry; sam fetcher pisany na dzień zbiórki (post-Register), ale jego REGUŁY pre-rejestrowane. Po Register — świeża zbiórka (seed 20260603). Patrz `p1_freeze_readiness_audit.md`.
