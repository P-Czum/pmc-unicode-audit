# P1 „Normalizacja" — audyt integralności danych (2026-06-05, Cowork)

Doktryna 3 warstw (.claude/skills/audyt-integralnosci). Dane: data/processed/p1_matrix_long.csv (816 000 wierszy = 4000 prac × 51 codepoint × 4 API), seed 20260603, snapshot 2026-06-04, operat SHA-256 83bef966…, DISJOINT overlap=0, N=4000 (greka 12,6%>9% → 4000).

## Warstwa 2 — skan automatyczny (data_integrity_scan.py): PASS
Dwie flagi, obie rozstrzygnięte jako known-good-by-design:
- **`domain` 100% pusty (816000/816000).** Kolumna występuje tylko w p1_fetch.py (legacy z Drogi A); NIE używana w żadnym skrypcie analizy ani wyniku. Droga B (SRS) porzuciła stratyfikację domenową. Manuskrypt jawnie mówi „bez stratyfikacji, bez ważenia" i NIE deklaruje analizy domenowej → spójne. Werdykt: BUG? NIE — by-design. Konsekwencja: eksploracyjna podgrupa domenowa (§E8) niewykonalna, ale nie obiecana.
- **232 prefiksy DOI** (wcześniejsze „1076" = artefakt testu na PMCID). W P1 daty pochodzą z oa_file_list (rok 2024), DOI NIE jest parsowany do dat → klasa buga z P2 (10.64898) nie dotyczy. Werdykt: known-good. Braki: doi 0,1% (3 prace), pmid 0,0% (1 praca), publisher 0,5% (21 prac) — realne NA, nie defaulty.

## Warstwa 3 — niezależny recompute z macierzy (anti-anchoring): PASS
Przeliczono od zera (własny Wilson, bez czytania results/ przy liczeniu) i porównano z kanonem:
- **16/16 komórek RQ1a** zgodnych co do sztuki: Δk=0, Δn=0 we wszystkich; maks. rozbieżność rate/CI = 0,0001 pp.
- **RQ2 coverage**: pubmed 3974/4000, crossref 3017/4000, openalex 3977/4000, s2 3933/4000 — wszystkie k/n identyczne z kanonem.
- **Funnel jats_positive**: typo 2114, math 639, greek 448, whitespace 1086 — zgodne.
- Drobnostka (nie błąd): pokrycia na granicy zaokrąglenia (openalex 99,425 → manuskrypt 99,43; s2 98,325 → 98,33) — k/n identyczne, różnica tylko w konwencji round-half-up vs half-even. Zalecenie: trzymać round-half-up konsekwentnie.

## Warstwa 1 — wierność źródła (XML↔CSV): NIE wykonana w Cowork
Wymaga surowego JATS/API (dostępne tylko w VSC). Była objęta ślepą repliką Modułem B (memory blind_replication_l6: seed 20260603, próba XML↔CSV). REKOMENDACJA przed depozytem: świeży spot-check 80 prac w VSC (pole-po-polu: jats_present, source_present per codepoint, oba na surowym XML/odpowiedzi API), zgodnie z protokołem skilla.

## Werdykt zbiorczy
Dane P1 PRZECHODZĄ warstwy 2 i 3 bez zastrzeżeń. Warstwa 1 do potwierdzenia świeżym spot-checkiem w VSC przed publicznym depozytem (operat znika ~VIII.2026). Liczby w manuskrypcie = recompute z tej sesji (warstwa 3), nie z pamięci.
