# P1 — ślepa re-analiza (anti-anchoring): PASS (2026-06-04)

Dwie niezależne implementacje policzyły estymandy z surowych danych. Replika była ŚLEPA (świeży wykonawca, brak dostępu do results/ i p1_analyze; własna implementacja Wilsona). Zgodność co do 0,1%.

| komórka (conditional) | primary (VS Code p1_analyze.py) | ślepa replika | zgoda |
|---|---|---|---|
| PubMed × typografia (kl.1) | 0,6% [0,3–1,0] LOSS | 12/2113 = 0,6% [0,3–1,0] LOSS | ✅ |
| OpenAlex × whitespace (kl.5) | 0,0% [0,0–0,4] LOSS | 0/1085 = 0,0% [0,0–0,4] LOSS | ✅ |
| PubMed math/greka/whitespace | faithful | 99,7/99,3/97,8% faithful | ✅ |
| Crossref kl.1/2/3/5 conditional | faithful | 98,0/99,2/98,2/98,6% faithful | ✅ |
| OpenAlex × typografia | partial | 34,0% [32,0–36,1] partial | ✅ |
| S2 × whitespace | partial | 59,6% [56,6–62,4] partial | ✅ |

Coverage: pubmed 99,4 · openalex 99,4 · s2 98,3 · crossref 75,4% — zgodne.
End-to-end Crossref (efekt luki): typo 78,0 · math 75,0 · greka 71,4 · whitespace 70,5% (replika).
N=4000 unikalnych prac, 4 źródła {pubmed, crossref, openalex, s2}. Brak braków/defaultów. Wszystkie eligible-n ≥ 326.

WNIOSEK: primary wyniki potwierdzone niezależnie. Anti-anchoring §G spełnione.
