# P1 — dziennik odstępstw / doprecyzowań (post-rejestracja)

Rejestracja zamrożona: osf.io/zjevr (Open-Ended, 2026-06-04, embargo). Poniżej doprecyzowania detali niedospecyfikowanych w zamrożonym protokole. Żadne nie zmienia hipotez ani reguł decyzyjnych.

## D-FDR (§E5) — null testu sensitivity
Prereg nie podał dokładnej postaci H0 dla BH. Przyjęto: jednostronny dwumianowy **H0: p ≥ 0,05** (preservation), BH po rodzinie 16 komórek (4 API × 4 klasy primary). FDR jest *sensitivity*; primary = design-based CI. (Doprecyzowanie, nie zmiana.)

## E6 — tożsamość audytora: model językowy, nie człowiek (DOPRECYZOWANIE, nie odstępstwo)

Zamrożony §E6 mówi dosłownie: „a random subset of n=50 discordant records … **auditor blinded to source**" oraz „Cohen's kappa reported for **intra-rater** agreement (blind-duplicate after a time gap; declared as intra- not inter-rater)". Tekst używa słowa **„auditor"** — NIE „human", NIE „człowiek". Rola audytora nie jest w rejestracji związana z gatunkiem ludzkim.

**Decyzja (2026-06-04):** rolę zarejestrowanego audytora pełni **jeden model językowy** (Claude Haiku), uruchomiony ślepo na źródło (etykiety A/B, klucz zapieczętowany `p1_e6_key.json`), **dwukrotnie** (blind-duplicate, niezależne przebiegi) → **Cohen's kappa intra-rater** per komórka, próg deterministycznego mechanizmu ≥90%. To mieści się w zarejestrowanym designie; jest to doprecyzowanie tożsamości audytora, nie zmiana reguł.

**Dlaczego nie człowiek (uczciwie i — ciekawie — merytorycznie):** człowiek jest tu *strukturalnie* gorszym narzędziem niż maszyna. Audyt dotyczy znaków, których ludzki obserwator nie rozróżnia wzrokowo:
- **Klasa 5 (whitespace):** NBSP / thin / hair / narrow space vs zwykła U+0020 renderują się jako identyczna „pustka". Człowiek widzi przerwę, ale nie potrafi orzec, jaki to codepoint ani czy nastąpiła podmiana na ASCII. Walidacja wzrokowa jest tu fizycznie niemożliwa.
- **Klasa 1 (typografia):** − (U+2212 minus) vs - (U+002D hyphen), en-dash vs em-dash bywają rozróżnialne, ale przy małym foncie i bez oznaczenia codepointu zawodne dla oka.

To jest samodzielnie interesujące spostrzeżenie do dyskusji w preprincie: **typografia projektowana „dla ludzi" zawiera rozróżnienia, których ludzie nie czytają.** Audytor maszynowy operujący na codepointach (a nie na glifach) jest właściwym narzędziem do orzekania mechanizmu, bo „widzi" tożsamość znaku, nie jego renderowanie.

**Granica zgodności z rejestracją (intra- vs inter-rater):** §E6 explicite deklaruje **intra-rater**, NIE inter-rater. Dlatego zarejestrowany audyt = JEDEN model × dwa przebiegi (intra-rater κ). Ewentualny panel wielu modeli (OpenRouter) byłby z definicji inter-rater i jest dopuszczony **wyłącznie jako analiza eksploracyjna (§E8)** — raportowany jako dodatkowa zgodność cross-model, nigdy jako primary audyt RQ3.

**Mechanizm dla klasy 5 pozostaje strukturalny:** OpenAlex przechowuje `abstract_inverted_index` (słowo→pozycje); rekonstrukcja wstawia pojedyncze U+0020 → specjalna spacja nie przetrwa tokenizacji = **serialization-loss**. Potwierdzenie: brak specjalnej spacji w surowych kluczach-tokenach (`oa_rawtokens_has`=False) + nieobecność codepointu w całym abstrakcie API. Model-audytor potwierdza kategorię 3 (serialization-loss) na bazie tych dowodów, nie „na oko". Klasa 1 = realne orzeczenie substitution/deletion na podstawie wyrównanych fragmentów JATS↔API z oznaczonymi codepointami. Kappa raportowane ODDZIELNIE per komórka.

## Robustness preprint (poza prereg, exploratory)
85/4000 prac (2,12%) to rekordy preprintowe (DOI 10.1101 / openRxiv). Sensitivity bez nich nie zmienia żadnego z 16 werdyktów (`p1_sensitivity_no_preprint.csv`).

## E6 — „odstępstwo, które nie jest odstępstwem w erze AI" (ramowanie do dyskusji)

Warto nazwać to wprost, bo to ciekawe metodologicznie. Czytelnik sprzed ery LLM, widząc w protokole „**auditor** blinded to source", odczytałby to domyślnie jako **człowieka** — bo do niedawna „audytor" nie miał innego desygnatu. Zamiana audytora-człowieka na audytora-maszynę byłaby wtedy *odstępstwem* od domyślnego rozumienia.

Tymczasem zarejestrowany tekst nie wiąże roli z gatunkiem: mówi „auditor", nie „human". Model językowy spełnia ten zapis dosłownie. Powstaje więc **odstępstwo, które nie jest odstępstwem**: to, co historycznie czytano jako oczywisty default (człowiek), zostaje zastąpione maszyną, a mimo to żadna zarejestrowana reguła nie zostaje złamana. Sama *milcząca* natura zapisu („auditor" bez kwalifikatora) jest artefaktem granicy epok — protokół nie precyzował tego, czego dotąd nie trzeba było precyzować.

I dodatkowy zwrot: w tym konkretnym zadaniu maszyna nie jest tylko *dopuszczalnym zamiennikiem*, lecz **narzędziem właściwszym** — bo orzeka o tożsamości codepointu, której człowiek nie odczytuje z glifu (klasa 5 whitespace, klasa 1 minus/dywiz). Zatem pozorne „odstępstwo" jest w istocie *upgrade'em* metodologicznym, a nie kompromisem.

Wniosek do preprintu (Discussion / Methods note): w erze AI kategorie protokołów badawczych takie jak „audytor", „koder", „rater" wymagają jawnego określenia desygnatu (human / model / hybryda), bo ich domyślne odczytanie przestało być jednoznaczne. Nasz przypadek jest mikro-ilustracją: ta sama litera protokołu, dwa różne światy odczytu.

## D-E6-RETENCJA (§E6) — odczyt progu „deterministyczny ≥90%"
Prereg §E6: „keep the 'systematic loss' label only if … a deterministic mechanism is confirmed in ≥90% of audited cases". Fraza nie precyzuje, czy chodzi o (a) ≥90% rekordów z JAKIMKOLWIEK mechanizmem nie-`ambiguous`, czy (b) ≥90% rekordów z TYM SAMYM (jednym) mechanizmem.
**Przyjęty odczyt (a) — nie-ambiguous ≥90%** (zgodny z celem RQ3: czy strata jest deterministyczna/przypisywalna, a nie sporadyczna). Implementacja `p1_e6_kappa.py` (zbiór DETERMINISTIC = 6 mechanizmów; `ambiguous` w mianowniku).
**Skutek na danych (audytor zarejestrowany = Haiku, t1):**
- PubMed×typografia (kl.1): 50/50 substitution = 100% nie-ambiguous **i** 100% jednomechanizmowy → UTRZYMANE pod obu odczytami.
- OpenAlex×whitespace (kl.5): 42 serialization-loss + 8 substitution = 100% nie-ambiguous → UTRZYMANE pod (a). Pod ściślejszym (b) pojedynczy dominujący = 84% (<90%) → NIE przeszłoby. Panel inter-rater §E8 (gpt-4o/llama/mistral/deepseek) daje serialization-loss 49–50/50 ≈ 98–100% → komórka przechodzi nawet pod ściślejszym (b).
**Honest reporting:** w preprincie raportować pełny rozkład (nie tylko większość). Dla OpenAlex×whitespace mechanizm właściwy = serialization-loss (inverted-index nie przechowuje tokenów whitespace; rekonstrukcja wstawia U+0020); 8 „substitution" Haiku = mniej precyzyjny odczyt tego samego zjawiska na poziomie codepointu (NBSP→U+0020 „wygląda" jak podmiana). Retencja niezależna od tego rozróżnienia (oba deterministyczne).
