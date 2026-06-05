# Wierność zapisu Unicode w biomedycznych API bibliograficznych: prerejestrowany audyt zbioru PMC Open Access

*Wersja robocza v1 — 2026-06-04. Wersja polska jest tekstem roboczym, w opracowaniu; wersja angielska (`p1_manuscript_v1_2026-06-04.md`) służy jako referencja. Wszystkie liczby pochodzą z zarejestrowanego badania (OSF osf.io/zjevr; prosta próba losowa N = 4000, PMC OA 2024, seed 20260603, zamrożony snapshot API z 2026-06-04) i są tożsame z plikami w `results/tables/`. NIE są to liczby z pilotażu prerejestracyjnego.*

**Autor:** Przemysław Czuma
**Czasopismo docelowe:** Scientometrics (Springer), ok. 6000 słów
**Roboczy tytuł z hookiem (preprint):** *Zgubione w serializacji: jak cztery biomedyczne API rozumieją ten sam abstrakt na cztery różne sposoby*

---

## Streszczenie (ok. 250 słów)

Biomedyczny text mining, analizy naukometryczne oraz budowa korpusów treningowych dla biomedycznych dużych modeli językowych (LLM) opierają się na wspólnym, rzadko sprawdzanym założeniu: że tekst abstraktu zwracany przez bibliograficzne API wiernie odtwarza to, co napisał autor. Założenie to testuje się w prerejestrowanym audycie (OSF osf.io/zjevr) czterech powszechnie używanych publicznych API: PubMed E-utilities, Crossref, OpenAlex i Semantic Scholar, przyjmując jako wspólny punkt odniesienia (ground truth) pliki JATS XML z PubMed Central (PMC). Z pełnej enumeracji podzbioru PMC Open Access za rok publikacji 2024 (≈700 000 rekordów) wylosowano prostą próbę 4000 anglojęzycznych artykułów badawczych i dla każdego z nich sprawdzono, czy znaki Unicode z czterech wstępnie zdefiniowanych klas obecne w abstrakcie JATS (interpunkcja typograficzna, symbole matematyczno-naukowe, litery greckie oraz specjalne odstępy) zostały zachowane przez poszczególne API. Dwie straty, systematyczne i deterministyczne, spełniły prerejestrowane kryterium (górna granica 95-procentowego przedziału ufności poniżej 5%): pole `<AbstractText>` w PubMedzie zachowało interpunkcję typograficzną zaledwie w 0,6% kwalifikujących się abstraktów (95% CI 0,3–1,0%), a OpenAlex zachował specjalne odstępy w 0% (0,0–0,4%). Ślepy audyt mechanizmu przypisał pierwszą stratę podmianie znaków, a drugą zaś serializacji przez indeks odwrócony. Symbole matematyczne i litery greckie były zachowywane wiernie (>95%) przez wszystkie cztery API. Niezależnie od tego Crossref nie zwrócił abstraktu dla 24,6% prac (pokrycie 75,4%, 95% CI 74,1–76,7%), przy czym braki koncentrują się u konkretnych wydawców (Elsevier i ACS: 0%). Wierność na poziomie znaków jest więc zależna od API i nieudokumentowana: ten sam tekst z wydawcy-deponowanego JATS niesie różne sygnatury powierzchniowe zależnie od serwującego API, co ma bezpośrednie konsekwencje dla narzędzi wrażliwych na tokenizację. Przekształcenia te są w dużej mierze niewidoczne dla ludzkiego czytelnika, lecz widoczne dla maszynowych potoków odczytu tekstu, co ma konsekwencje dla bibliometrii wrażliwej na tokenizację, budowy korpusów i znakowych wskaźników pisania wspomaganego przez LLM.

---

## 1. Wprowadzenie (ok. 800 słów)

### 1.1 Problem i motywacja

Biomedyczny text mining, analizy naukometryczne oraz budowa korpusów treningowych dla biomedycznych modeli językowych (LLM) łączy jedno fundamentalne założenie: że tekst abstraktu pobrany przez bibliograficzne API (interfejs programistyczny) jest wiernym odwzorowaniem tego, co napisał autor. Założenia tego niemal się nie weryfikuje. Tymczasem między autorem a narzędziem czytelnika stoi łańcuch przekształceń: przygotowanie manuskryptu, deponowanie przez wydawcę, serializacja w API, z których każde może po cichu odrzucić informację na poziomie pojedynczych znaków. W analizowanej niżej, prerejestrowanej próbie losowej prac z PMC Open Access (PMC OA) cztery główne biomedyczne API stosują niespójne i nieujednolicone polityki normalizacji znaków Unicode obecnych w źródłowym pliku JATS. Dwie z tych polityk osiągają poziom *straty systematycznej* w świetle rygorystycznego, wcześniej zdefiniowanego kryterium statystycznego: pole `<AbstractText>` PubMedu podmienia interpunkcję typograficzną w praktycznie każdym zawierającym ją abstrakcie, a OpenAlex usuwa wszystkie warianty specjalnych odstępów, jako strukturalną konsekwencję sposobu przechowywania abstraktów. Efektem zbiorczym jest to, że ten sam tekst z wydawcy-deponowanego JATS niesie jakościowo różne sygnatury powierzchniowe zależnie od tego, które API ją serwuje. Wzorce te nie są ani udokumentowane przez dostawców, ani spójne między nimi, ani dotąd skwantyfikowane względem wspólnego punktu odniesienia w schemacie prerejestrowanym.

### 1.2 Stan badań i jego ograniczenia

Najnowsza naukometria zaczęła przeszukiwać biomedyczne abstrakty pod kątem śladów pisania wspomaganego przez AI. Kobak i wsp. (2025) wykorzystali zrzuty bazowe MEDLINE do wskazania „nadmiarowego słownictwa", słów takich jak *delve*, *intricate* czy *underscore*, których częstość gwałtownie wzrosła po udostępnieniu ChatuGPT w listopadzie 2022 r. Keck (2025) odnotował wyraźny wzrost częstości myślnika (em-dash) w abstraktach pobieranych z OpenAlex. Liang i wsp. (2024) udokumentowali na dużą skalę treści modyfikowane przez LLM w recenzjach konferencyjnych. Prace te łączy wspólny fundament metodologiczny: każda traktuje abstrakt *w postaci zwracanej przez wybrane przez siebie źródło*: zrzut MEDLINE, API OpenAlex albo zeskrobany tekst, nie sprawdzając, czy źródło to zachowuje tekst tak, jak napisał go autor. Dla cech leksykalnych złożonych z podstawowych liter łacińskich jest to zwykle bezpieczne. Dla cech typograficznych, matematycznych i stylistycznych niesionych przez rzadsze znaki Unicode: myślnika (U+2014), dywizu unikodowego (U+2010), znaku minus (U+2212), liter greckich czy specjalnych odstępów — już nie. Ma to szczególne znaczenie dla sygnałów znakowych: współczesne tokenizery LLM są wrażliwe na konkretne punkty kodowe, więc podmiana U+2014 na U+002D albo U+03B2 („β") na łańcuch ASCII „beta" zmienia wynikową sekwencję tokenów oraz każdy wektor zanurzeń (embedding) i każdą statystykę rozkładową z niej policzoną. Istnieją porównania międzybazowe, lecz dotyczą innych warstw: klasyfikacji typów dokumentów i kompletności metadanych (np. arXiv:2406.15154), a nie wierności tekstu na poziomie znaku. Udokumentowane jest też niedeponowanie abstraktów do Crossref przez część dużych wydawców komercyjnych (Kramer 2024; Crossref) oraz to, że rekonstrukcja z indeksu odwróconego OpenAlex gubi formatowanie i interpunkcję (dokumentacja OpenAlex; arXiv:2512.16434). Żadna z tych prac nie mierzy jednak wierności pojedynczych znaków ani nie zestawia czterech API względem wspólnego źródła. Według najlepszej wiedzy autora żadna wcześniejsza praca nie porównała systematycznie wierności abstraktów w głównych biomedycznych API względem wspólnego ground truth w schemacie prerejestrowanym.

### 1.3 Niniejsze badanie

Wypełnia się tę lukę prerejestrowanym audytem (OSF osf.io/zjevr, rejestracja typu Open-Ended, zamrożony instrument i kod ekstrakcji), porównującym cztery główne biomedyczne API: PubMed E-utilities, Crossref, OpenAlex i Semantic Scholar, z plikami JATS XML z PMC jako ground truth. Z pełnej enumeracji FTP podzbioru PMC OA za 2024 r. wylosowano pojedynczą prostą próbę 4000 anglojęzycznych artykułów badawczych (bez stratyfikacji, bez ważenia) i dla każdej pracy pytano, w obrębie danej klasy znaków, czy choć jeden znak tej klasy obecny w abstrakcie JATS przetrwał w abstrakcie zwróconym przez dane API. Raportuje się dwa współrzędne estymandy (co-primary). *Zachowanie warunkowe* (RQ1a): odsetek prac zachowujących znak wśród prac *kwalifikujących się* (JATS-pozytywnych dla klasy **oraz** mających niepusty abstrakt z API); izoluje warstwę obsługi znaków przez API. *Zachowanie dostępne end-to-end* (RQ1b): odsetek wśród **wszystkich** prac JATS-pozytywnych, dla których API zwraca niepusty abstrakt **i** znak jest zachowany; łączy dostępność z wiernością i jest raportowany osobno, aby nigdy nie mieszać pokrycia (deponowanie przez wydawcę) z wiernością (normalizacja w API). Wcześniej zdefiniowana reguła decyzyjna klasyfikuje każdą komórkę API × klasa jako *stratę systematyczną* (górna granica 95% CI < 5%), *wierną* (dolna granica 95% CI > 90%) albo *częściową*. Dla każdej komórki uznanej za stratę systematyczną przeprowadzono ślepy audyt mechanizmu na surowych odpowiedziach, by potwierdzić, że strata jest deterministyczna i przypisywalna do konkretnego etapu pipeline'u. Lukę pokryciową Crossref na poziomie dokumentu traktuje się jako zjawisko strukturalnie odrębne: wynik niedeponowania przez wydawcę, a nie normalizacji znaków; raportuje się ją osobno. Ramą interpretacyjną jest tu konsument tekstu: omawiane zmiany są niewidoczne dla człowieka, lecz widoczne dla maszyny, a więc istotne właśnie dlatego, że literaturę coraz częściej czytają narzędzia, nie ludzie. Względem wcześniejszych prac luka Crossref oraz utrata odstępów w OpenAlex są znane jakościowo (Kramer 2024; dokumentacja OpenAlex); kwantyfikuje się je. Nowa jest deterministyczna normalizacja typograficzna pola AbstractText PubMedu oraz integrujący, prerejestrowany audyt czterech API względem wspólnego źródła. Wniosek nadrzędny: bibliometria na poziomie znaku jest zależna od źródła; bez walidacji na poziomie API mierzony sygnał stylistyczny może być cechą rurociągu metadanych, a nie literatury.

---

## 2. Metody (ok. 1200 słów)

### 2.1 Prerejestracja i odtwarzalność

Badanie zostało zarejestrowane w OSF Registries przed zbiórką danych (osf.io/zjevr, rejestracja Open-Ended, embargo do preprintu). Zamrożony instrument, czyli lista 51 docelowych punktów kodowych z a priori przypisanymi klasami (`p1_codepoints_v1.csv`, suma SHA-256 zapisana w rejestracji), oraz zamrożony kod ekstrakcji (`p1_extract_v1.py` z zestawem 36 testów) zostały zahaszowane w momencie rejestracji; żadnego z nich nie modyfikowano po zbiórce. Szczegóły niedospecyfikowane w rejestracji (dokładna postać hipotezy zerowej testu sensitivity FDR; odczyt progu „mechanizm deterministyczny ≥ 90%"; tożsamość audytora mechanizmu) opisuje porejestracyjny dziennik odstępstw (`docs/internal/p1_deviations.md`); żaden z tych zapisów nie zmienia hipotezy ani reguły decyzyjnej. Wszystkie losowania używały seeda 20260603, a wszystkie cztery API odpytano względem pojedynczego zamrożonego snapshotu z 2026-06-04.

### 2.2 Schemat badania i operat losowania

Audytowano zachowanie znaków Unicode w czterech powszechnie używanych publicznych API metadanych biomedycznych: PubMed E-utilities (`efetch`), Crossref (`message.abstract`), OpenAlex (`abstract_inverted_index`) i Semantic Scholar (`abstract`), względem ground truth dostarczanego przez wydawcę, czyli plików JATS XML pobieranych z PMC przez `efetch db=pmc`. Operatem losowania była pełna enumeracja FTP podzbioru PMC OA (`oa_file_list.csv`), zawężona do roku publikacji 2024 i anglojęzycznych artykułów badawczych (≈700 000 PMCID). Użycie enumeracji FTP zamiast `esearch` omija nieudokumentowany limit paginacji (`retstart` ≤ 9998) i zapewnia każdemu rekordowi znane, równe prawdopodobieństwo doboru. Wylosowano pojedynczą **prostą próbę losową** N = 4000 (bez stratyfikacji, bez ważenia), celowe uproszczenie przyjęte po recenzji metodologicznej w miejsce wcześniejszego schematu stratyfikowanego, zachowanego wyłącznie jako zarchiwizowana alternatywa. Wstępny przegląd (pre-screen) pierwszych M = 500 rekordów, rozłączny z próbą analityczną (analityczne N = 4000 to *kolejne* rekordy w permutacji, więc nakładanie jest zerowe) posłużył potwierdzeniu, że klasy rzadkie przekroczą minimalny próg liczebności.

Populacją docelową jest zatem **podzbiór PMC Open Access, anglojęzyczne artykuły badawcze, rok publikacji 2024**, a nie „literatura biomedyczna" jako całość. Ponieważ wszystkie cztery API porównuje się z *tym samym* odniesieniem JATS, porównania międzyAPI są wewnętrznie trafne niezależnie od ewentualnego sufitu samego JATS (§5.3).

### 2.3 Docelowe punkty kodowe i klasy znaków

Śledzono 51 punktów kodowych Unicode pogrupowanych w sześć klas, z których każda została wybrana a priori na podstawie udokumentowanego powodu (poświadczenie w plikach JATS pilotu; udokumentowane podmiany NCBI/Crossref; konsekwencja dla tokenizacji downstream). Cztery klasy są **podstawowe**: (1) interpunkcja typograficzna (myślniki/dywizy U+2010, U+2011, U+2013, U+2014, U+2212 oraz cudzysłowy drukarskie U+2018, U+2019, U+201C, U+201D); (2) symbole matematyczno-naukowe (±, ×, ≤, ≥, °, znak mikro µ, Å, ‰ oraz znak minus U+2212); (3) litery greckie (małe i wielkie, z rozróżnieniem znaku mikro U+00B5 od greckiej mu U+03BC); oraz (5) specjalne odstępy (NBSP U+00A0, cienkie/włosowe/wąskie spacje). Dwie klasy są **eksploracyjne**: (4) indeksy dolne/górne, gdzie odróżnia się punkt kodowy Unicode (², ₁) od znacznika strukturalnego `<sup>`/`<sub>` (estymand to tu autorska częstość upstream, RQ4); oraz (6) heterogeniczna klasa różne (punktor, wielokropek, ®, ©), raportowana opisowo i nigdy niedeterminująca liczebności próby.

### 2.4 Ekstrakcja (zamrożona)

Dla JATS bierze się `<front>/<article-meta>/<abstract>`, wykluczając `<trans-abstract>`; abstrakty strukturalne konkatenuje się; `<label>`/`<title>` sekcji są uwzględniane. Zawartości MathML (`<mml:*>`) nie liczy się jako tekstu Unicode, lecz rejestruje się osobno jako „matematykę-jako-strukturę". W `<sup>`/`<sub>` oddziela się punkt kodowy Unicode od znacznika strukturalnego. Elementy `<AbstractText>` PubMedu konkatenuje się; abstrakt Crossref oczyszcza się ze znaczników zamrożonym algorytmem zachowującym odstępy Unicode; OpenAlex rekonstruuje się z `abstract_inverted_index`, porządkując tokeny wg pozycji i łącząc pojedynczą spacją U+0020; abstrakt Semantic Scholar bierze się jako czysty tekst.

### 2.5 Estymandy, przedziały i reguła decyzyjna

Dla każdej komórki API × klasa raportuje się dwa estymandy współrzędne. **Zachowanie warunkowe** (RQ1a) to odsetek zachowujących ≥ 1 znak klasy wśród prac *kwalifikujących się* (JATS-pozytywnych dla klasy **oraz** mających niepusty abstrakt z API); izoluje warstwę obsługi znaków. **Zachowanie dostępne end-to-end** (RQ1b) to odsetek wśród **wszystkich** prac JATS-pozytywnych, dla których API zwraca niepusty abstrakt **i** znak jest zachowany; łączy dostępność z wiernością i jest raportowany osobno, aby pokrycia (deponowanie przez wydawcę) nigdy nie mylić z wiernością (normalizacja w API). Przedziałem podstawowym jest 95% CI Wilsona; Clopper-Pearson raportuje się jako przedział sensitivity. Komórkę klasyfikuje się jako **stratę systematyczną**, gdy górna granica 95% CI jest poniżej 5%; jako **wierną**, gdy dolna granica przekracza 90%; jako **częściową** w pozostałych przypadkach. Komórka kwalifikuje się do twardego werdyktu tylko przy liczebności kwalifikującej się ≥ 75. Wyłącznie jako analizę sensitivity (badanie nie opiera się na testach hipotez) raportuje się jednostronne testy dwumianowe z korektą FDR Benjaminiego-Hochberga (H0: zachowanie p ≥ 0,05) w rodzinie 16 komórek (4 API × 4 klasy podstawowe).

### 2.6 Pokrycie i nieignorowalna brakowość

Pokrycie (RQ2) to odsetek prac, dla których dane API zwraca niepusty abstrakt (CI Wilsona), z dodatkowym rozbiciem Crossref na grupy wydawców. Ponieważ niedeponowanie do Crossref jest prawdopodobnie nieignorowalne, estymand end-to-end dla Crossref ogranicza się granicami Manskiego w wariancie najgorszego przypadku (abstrakty brakujące przyjęte jako 0% zachowania dla granicy dolnej i 100% dla górnej), raportowanymi jako przedziały, a nie punktowo.

### 2.7 Audyt mechanizmu (RQ3)

Dla każdej komórki uznanej za stratę systematyczną wylosowano podzbiór n = 50 rekordów rozbieżnych (seed 20260603) i przekazano je **audytorowi zaślepionemu na źródło** (rekordy oznaczone wyłącznie „A"/„B"; klucz zapieczętowany do końca kodowania). Audytor przypisywał jeden mechanizm z ustalonego zbioru: podmiana (substitution), usunięcie (deletion), oczyszczanie HTML/XML (HTML-XML-stripping), strata serializacyjna (serialization-loss), normalizacja specyficzna dla pola (field-specific normalization), nieobecność w źródle API (upstream-absent-in-API-source) lub niejednoznaczne (ambiguous). Zarejestrowany tekst mówi o **audytorze** (nie konkretnie o człowieku) oraz o **wewnątrzsędziowskiej** (intra-rater) zgodności Cohena z powtórnego, ślepego kodowania. Ponieważ omawiane znaki nie są wzrokowo rozróżnialne dla człowieka: NBSP i zwykła spacja renderują się identycznie, a minus i dywiz są dla oka zawodne przy małym rozmiarze. Jako zarejestrowanego, zaślepionego audytora użyto pojedynczego modelu językowego (Claude Haiku), uruchomionego dwukrotnie (ślepy duplikat, niezależne przebiegi), co dało wewnątrzsędziowski współczynnik kappa. Próg „mechanizm deterministyczny potwierdzony w ≥ 90%" odczytuje się jako ≥ 90% rekordów nie-`ambiguous` (zgodnie z celem RQ3, którym jest wykazanie, że strata jest deterministyczna, a nie sporadyczna), z `ambiguous` w mianowniku. Jako wyraźnie oznaczoną analizę eksploracyjną (nie zarejestrowany audyt, który z założenia jest wewnątrzsędziowski) przepuszczono dodatkowo te same ślepe rekordy przez panel czterech kolejnych modeli i raportuje się zgodność międzysędziowską (inter-rater). Reguła retencji pozostaje bez zmian: etykietę „strata systematyczna" utrzymuje się tylko wtedy, gdy spełnione są oba kryteria: górnego CI oraz ≥ 90% mechanizmu deterministycznego.

---

### 2.8 Kontrole walidacyjne

Przed analizą sprawdzono kilka punktów, o które recenzent zapyta wprost. **Mapowanie identyfikatorów** PMCID→PMID/DOI nie powiodło się dla 1–3 prac na źródło (manifest pobrań); rekordy te policzono jako niedostępne w danym API (warstwa pokrycia), nie jako stratę znaku. **Wiele elementów `<AbstractText>`** (abstrakty strukturalne) konkatenowano w kolejności wystąpienia. **Pusty abstrakt** wykrywano jako brak niepustego pola tekstowego (flaga `source_eligible=false`); dotyczyło to m.in. 962 prac bez zdeponowanego abstraktu w Crossref oraz 25 pustych w PubMed, które wchodzą do warstwy pokrycia (RQ2), nie wierności (RQ1a). **Encje HTML/XML dekodowano przed porównaniem** (`html.unescape` dla Crossref; parser XML dla `<AbstractText>`), aby np. `&#x2014;` liczyć jako U+2014, a nie jako ciąg ASCII. **Metryka jest na poziomie klasy** (zachowanie co najmniej jednego znaku danej klasy, „any-survival”), nie exact per-codepoint; litery greckie małe i wielkie liczono łącznie w klasie 3. Przy ekstrakcji Crossref **odstępy Unicode celowo nie są zwijane**, by nie zafałszować klasy 5.

## 3. Wyniki (ok. 2000 słów)

Spośród 4000 wylosowanych prac abstrakt JATS zawierał co najmniej jeden docelowy znak z klas podstawowych w następujących liczbach: interpunkcja typograficzna w 2114 (52,9%), specjalne odstępy w 1086 (27,2%), symbole matematyczno-naukowe w 639 (16,0%) oraz litery greckie w 448 (11,2%). Każda klasa podstawowa przekroczyła zatem próg liczebności kwalifikującej się ≥ 75 dla każdego API. Tabela 1 podaje zachowanie warunkowe (RQ1a) dla wszystkich szesnastu komórek podstawowych; Tabela 2 podaje pokrycie (RQ2).  Całość 16 komórek przedstawiono też jako mapę cieplną (Rycina 1).

![Rycina 1](p1_heatmap_api_class.png)

**Rycina 1. Warunkowe zachowanie Unicode (RQ1a), API × klasa znaków.** Odsetek kwalifikujących się abstraktów zachowujących co najmniej jeden znak danej klasy (N=4000, PMC OA 2024). Czerwień = strata, zieleń = wierność; komórki straty systematycznej oznaczono „LOSS”. Dwie takie komórki: PubMed × typografia (0,6%) oraz OpenAlex × odstępy (0,0%).

### 3.1 Dwie straty systematyczne i deterministyczne

Dwie z szesnastu komórek podstawowych spełniły prerejestrowane kryterium straty systematycznej (górna granica 95% CI < 5%):

**PubMed × interpunkcja typograficzna.** Wśród 2113 kwalifikujących się prac PubMed zachował unikodową typografię zaledwie w **0,6%** (12/2113; 95% CI Wilsona 0,3–1,0%). Test z korektą FDR był rozstrzygający (p_adj ≈ 1,1 × 10⁻³⁰). Strata ogranicza się do pola `<AbstractText>` i jest nieobecna w źródle JATS: myślniki, dywiz unikodowy, półpauza, znak minus i cudzysłowy drukarskie zostają podmienione na odpowiedniki ASCII (U+002D, U+0027 itd.).

**OpenAlex × specjalne odstępy.** Wśród 1085 kwalifikujących się prac OpenAlex zachował specjalne odstępy w **0,0%** (0/1085; 95% CI Wilsona 0,0–0,4%; FDR p_adj ≈ 5,4 × 10⁻²⁴). Nie przetrwał żaden NBSP ani spacja cienka, włosowa czy wąska, ponieważ `abstract_inverted_index` przechowuje wyłącznie tokeny słów i ich pozycje; rekonstrukcja wstawia między tokeny pojedynczą zwykłą spację U+0020, więc dowolny niestandardowy odstęp jest strukturalnie nieodtwarzalny. Utrata formatowania przy rekonstrukcji indeksu odwróconego jest jakościowo odnotowywana (dokumentacja OpenAlex; arXiv:2512.16434); dostarczono jej pierwszej prerejestrowanej kwantyfikacji.

Żadna inna komórka nie zbliżyła się do progu straty. To jedyne dwie straty systematyczne w zarejestrowanej rodzinie i obie replikują dwie predykcje zarejestrowane z wyprzedzeniem.

### 3.2 Symbole matematyczne i litery greckie są wszędzie zachowywane wiernie

Każde API zachowało symbole matematyczno-naukowe i litery greckie na poziomie wiernym (dolna granica 95% CI > 90% we wszystkich ośmiu komórkach). Warunkowe zachowanie symboli matematycznych mieściło się w przedziale od 95,4% (Semantic Scholar) do 99,7% (PubMed); liter greckich od 95,2% (Semantic Scholar) do 99,3% (PubMed). Znaki niosące ładunek semantyczny w piśmiennictwie biomedycznym: β w „β-bloker", ± w przedziale ufności, µ w „µg" — przechodzą zatem warstwę metadanych nienaruszone we wszystkich czterech API. Straty opisane w §3.1 dotyczą znaków *typograficznych* i *odstępów*, a nie *semantycznych*.

### 3.3 Komórki częściowe

Dwie komórki sklasyfikowano jako *częściowe* (ani wierne, ani strata systematyczna): OpenAlex × interpunkcja typograficzna na poziomie **34,0%** (715/2101; 95% CI 32,0–36,1%) oraz Semantic Scholar × specjalne odstępy na poziomie **59,6%** (642/1078; 95% CI 56,6–62,4%). Częściowe zachowanie typografii w OpenAlex wynika z tego, że niektóre znaki typograficzne (np. cudzysłowy i myślniki wewnątrz tokenów) przeżywają tokenizację indeksu odwróconego, a inne nie; częściowe zachowanie odstępów w Semantic Scholar plasuje się pośrednio między całkowitą stratą OpenAlex a wiernym zachowaniem PubMedu/Crossref.

**Tabela 1. Warunkowe zachowanie Unicode (RQ1a), 4 API × 4 klasy podstawowe.** Komórka = zachowane / kwalifikujące się (%), 95% CI Wilsona, werdykt.

| Klasa | PubMed | Crossref | OpenAlex | Semantic Scholar |
|---|---|---|---|---|
| Typograficzne | 0,6% (12/2113) [0,3–1,0] **STRATA** | 98,0% (1648/1682) [97,2–98,5] wierne | 34,0% (715/2101) [32,0–36,1] częściowe | 96,1% (2006/2088) [95,2–96,8] wierne |
| Matematyczne | 99,7% (636/638) [98,9–99,9] wierne | 99,2% (479/483) [97,9–99,7] wierne | 97,0% (617/636) [95,4–98,1] wierne | 95,4% (604/633) [93,5–96,8] wierne |
| Greckie | 99,3% (445/448) [98,0–99,8] wierne | 98,2% (320/326) [96,0–99,2] wierne | 95,5% (426/446) [93,2–97,1] wierne | 95,2% (419/440) [92,8–96,9] wierne |
| Odstępy | 97,8% (1061/1085) [96,7–98,5] wierne | 98,6% (766/777) [97,5–99,2] wierne | 0,0% (0/1085) [0,0–0,4] **STRATA** | 59,6% (642/1078) [56,6–62,4] częściowe |

### 3.4 Pokrycie i luka deponowania w Crossref

Pokrycie (RQ2) było niemal pełne dla trzech API: PubMed 99,35% (95% CI 99,05–99,56), OpenAlex 99,43% (99,14–99,62), Semantic Scholar 98,33% (97,88–98,68), natomiast Crossref nie zwrócił abstraktu dla niemal co czwartej pracy: **pokrycie 75,4%** (3017/4000; 95% CI 74,1–76,7%), czyli **24,6% luki na poziomie dokumentu**. Luka ta jest silnie zależna od wydawcy (Tabela 2b): MDPI, Frontiers, OUP, PLoS i SAGE zdeponowały abstrakty dla 100% wylosowanych prac, podczas gdy **Elsevier (0/360) i American Chemical Society (0/105) nie zdeponowały żadnego**, a Springer plasował się na 75,0%. Rozbicie na wydawców jest opisowe i eksploracyjne (pełna tabela w suplemencie); grupy łączą wydawców o 100-procentowym deponowaniu wyłącznie dla zwięzłości. Luka Crossref jest więc zjawiskiem deponowania przez wydawcę, a nie normalizacji znaków, i traktuje się ją jako strukturalnie odrębną od strat z §3.1. Jest to zgodne z wcześniejszymi obserwacjami, że część dużych wydawców komercyjnych (m.in. Elsevier, ACS) nie deponuje abstraktów do Crossref (Kramer 2024; Crossref); wkładem autora jest kwantyfikacja tej luki w operacie PMC OA 2024 i powiązanie jej z raportowaniem wierności znakowej.

**Tabela 2. Pokrycie per API (RQ2).**

| API | Niepuste / N | Pokrycie | 95% CI |
|---|---|---|---|
| PubMed | 3974 / 4000 | 99,35% | 99,05–99,56 |
| OpenAlex | 3977 / 4000 | 99,43% | 99,14–99,62 |
| Semantic Scholar | 3933 / 4000 | 98,33% | 97,88–98,68 |
| Crossref | 3017 / 4000 | 75,43% | 74,07–76,73 |

**Tabela 2b. Pokrycie abstraktów w Crossref wg grupy wydawcy (wybór).** Elsevier i ACS nie deponują abstraktów; kilku wydawców deponuje wszystkie.

| Grupa wydawcy | n | Pokrycie |
|---|---|---|
| MDPI / Frontiers / OUP / PLoS / SAGE | 1416 | 100% |
| Wiley | 218 | 99,1% |
| Wolters Kluwer (Ovid) | 117 | 96,6% |
| Springer Nature | 1042 | 75,0% |
| Pozostali | 659 | 61,8% |
| Elsevier BV | 360 | 0% |
| American Chemical Society | 105 | 0% |

### 3.5 Rozdział estymandów ma znaczenie: end-to-end vs warunkowo

Osobne raportowanie dwóch estymandów współrzędnych jest dla Crossref brzemienne w skutki. Warunkowo, przy obecnym abstrakcie, Crossref jest *wierny* we wszystkich czterech klasach (97,9–98,6%). Ponieważ jednak czwarta część prac w ogóle nie ma abstraktu w Crossref, estymand **end-to-end** (dostępne zachowanie) spada do 78,0% (typograficzne), 75,0% (matematyczne), 71,4% (greckie) i 70,5% (odstępy). Granice Manskiego, niezakładające niczego o mechanizmie brakowości, umieszczają estymand end-to-end Crossref dla typografii w przedziale [78,0%, 98,4%], a dla odstępów w [70,5%, 99,0%]. Czytelnik, który po cichu warunkowałby na dostępności, uznałby Crossref za najwierniejsze API dla typografii; czytelnik, który potrzebuje, by abstrakt istniał, zastanie jego brak co czwarty raz. Oba stwierdzenia są prawdziwe, ale dla różnych estymandów, i właśnie dlatego raportuje się oba.

### 3.6 Audyt mechanizmu: obie straty są deterministyczne

Ślepy audyt mechanizmu potwierdził obie straty systematyczne jako deterministyczne (Tabela 3). Dla **PubMed × typografia** zarejestrowany audytor (Claude Haiku, dwa ślepe przebiegi) przypisał `substitution` wszystkim 50/50 audytowanym rekordom (100% deterministyczne). Dla **OpenAlex × odstępy** 50/50 rekordów było deterministycznych: 42 `serialization-loss` i 8 `substitution`, czyli 100% nie-`ambiguous`, co przekracza próg retencji ≥ 90%. (Przy ściślejszym odczycie jednomechanizmowym komórka OpenAlex wyniosłaby 84% serialization-loss; raportuje się pełny rozkład zamiast samej większości i zaznacza się, że `substitution` i `serialization-loss` opisują to samo obserwowalne zjawisko: niestandardowy odstęp oddany jako U+0020, przy czym to serializacja jest mechanizmem trafnym ze względu na strukturę indeksu odwróconego.) Wewnątrzsędziowski współczynnik kappa Cohena wyniósł 1,000. Obie straty zostały zatem **utrzymane** zgodnie z prerejestrowaną regułą.

Jako eksploracyjny test międzysędziowski te same ślepe rekordy zakodował czteromodelowy panel (GPT-4o, Llama-3.1-70B, Mistral-Large, DeepSeek); każdy model był w 100% deterministyczny w obu komórkach, dominujące mechanizmy były jednomyślne, zgodność z zarejestrowanym audytorem Haiku wyniosła 91–92%, a kappa Fleissa dla panelu wyniosła 0,977. Ustalenie o mechanizmie jest więc odporne w obrębie pięciu modeli od czterech dostawców. Mając potwierdzony mechanizm deterministyczny, znosi się zarejestrowaną klauzulę dyscypliny językowej (§E9) dla obu komórek i opisuje się je jako deterministyczne przekształcenie pola zgodne z normalizacją, a nie jedynie zaobserwowaną stratę.

**Tabela 3. Audyt mechanizmu dla dwóch komórek straty systematycznej (n = 50 każda, zaślepione na źródło).**

| Komórka | Mechanizm dominujący | Deterministyczne | Kappa intra (Haiku) | Kappa Fleissa (panel) |
|---|---|---|---|---|
| PubMed × typografia | substitution (50/50) | 100% | 1,000 | 0,977 |
| OpenAlex × odstępy | serialization-loss (42/50) + substitution (8/50) | 100% | 1,000 | 0,977 |

### 3.7 Zejście na poziom pojedynczego znaku: gdzie strata realnie boli

Werdykty klasowe maskują duże różnice wewnątrz klas typograficznej i odstępowej. Tabela 4 podaje zachowanie warunkowe dla najczęstszych znaków z osobna (analiza opisowa, w obrębie klas pierwszorzędowych).

**Tabela 4. Zachowanie warunkowe wybranych pojedynczych znaków (%), wg prewalencji w JATS.**

| Znak | Prew. JATS | PubMed | Crossref | OpenAlex | S2 |
|---|---:|---:|---:|---:|---:|
| – en dash | 1082 (27%) | 0,6 | 97,6 | 36,9 | 95,2 |
| ’ apostrof / cudzysłów poj. | 862 (22%) | 0,2 | 97,7 | 24,5 | 95,5 |
| thin space | 661 (17%) | 98,6 | 98,6 | 0,0 | 93,8 |
| NBSP | 590 (15%) | 95,9 | 96,9 | 0,0 | 8,4 |
| − minus | 252 | 0,8 | 98,0 | 62,2 | 92,8 |
| ‐ dywiz unikodowy | 204 | 0,0 | 96,5 | 34,3 | 87,6 |
| — em dash | 104 (2,6%) | 1,0 | 96,4 | 26,9 | 92,3 |

Płyną z tego trzy obserwacje. Po pierwsze, najczęstszą ofiarą PubMedu nie jest myślnik, lecz **apostrof** (22% prac), a jego podmiana (kędzierzawy → prosty) jest znaczeniowo zerowa. Po drugie, „częściowość" Semantic Scholar dla odstępów rozpada się na dwa różne zachowania: thin space zachowany (93,8%), NBSP zabity (8,4%); agregat to ukrywał. Po trzecie, i najważniejsze dla interpretacji, straty rozkładają się na trzy poziomy realnej szkody:

- **Kosmetyka dla człowieka** (podmiana na ekwiwalent ASCII): apostrofy i cudzysłowy, minus (→ standardowy ASCII minus), wszystkie specjalne odstępy → zwykła spacja. Dominują surowe liczby strat, lecz są znaczeniowo nieszkodliwe *dla ludzkiego czytelnika*.
- **Szkoda dla dopasowania programatycznego**: en-dash i dywiz unikodowy w zakresach i związkach łamią wyrażenia regularne, słowniki i deduplikację po tekście („300–500 mg" pobrane z PubMedu staje się „300-500 mg").
- **Szkoda dla pomiaru, nie znaczenia**: em-dash niewiele znaczy dla czytelnika, lecz jest sygnałem badawczym (marker AI), więc jego utrata uderza w mierzalność, nie w treść.

To, *dla kogo* znak ginie (człowieka czy maszyny), rozwija się w §4.2; tu odnotowuje się jedynie, że „niewidoczne dla człowieka" nie znaczy „nieszkodliwe".

---

## 4. Dyskusja

### 4.1 Sedno: tekst niewidoczny dla człowieka, widoczny dla maszyny

Ta sama praca nie dociera do każdego odbiorcy w tej samej postaci: zależnie od API abstrakt ma interpunkcję spłaszczoną do ASCII (PubMed), usunięte specjalne odstępy (OpenAlex), zachowaną typografię (Crossref, gdy obecny) albo brak abstraktu (Crossref, u części wydawców). Dla człowieka wersje te są nieodróżnialne (np. „300–500" i „300-500"), i właśnie ta równoważność jest problemem: różnice są niewidoczne dla recenzentów i autorów, a widoczne dla maszyn czytających literaturę masowo. Skutki normalizacji lądują więc tam, gdzie ludzka kontrola nie sięga.

### 4.2 Szkoda jest funkcją konsumenta, nie znaku

Stopniowanie strat wedle „ile znaczą" mierzy szkodę ludzkim okiem, miernikiem przed-LLM-owym, sprzecznym z pracą o maszynowym odbiorze. Właściwe ujęcie jest względem konsumenta, na trzech poziomach pewności. **Reprezentacja (pewne):** każda podmiana zmienia bajty, a więc tokeny, a w potokach bez wcześniejszej normalizacji Unicode także embedding lub hash; „kosmetyka" nie istnieje dla maszyny. **Operacje deterministyczne (pewne):** wszystko, co dopasowuje, deduplikuje lub zlicza na dosłownym łańcuchu, rozjeżdża się przy podmianie. **Kognicja modelu (otwarte):** czy model *rozumie* wariant inaczej, to osobne pytanie empiryczne, którego się nie rozstrzyga. Czytane ludzkim okiem większość zmian PubMedu jest kosmetyką (cudzysłowy, minus, odstępy); naprawdę znaczące straty są wąskie: en-dash i dywiz unikodowy (łamią dopasowanie programatyczne zakresów i związków) oraz em-dash (uderza w pomiar, nie w znaczenie; §4.4).

### 4.3 Dwie straty, dwa miejsca, dwie naprawy

Dwie systematyczne straty różnią się tym, gdzie powstają i co by je naprawiło. Podmiana typograficzna w PubMedzie to **polityka redakcyjna specyficzna dla pola**, ograniczona do `<AbstractText>`, deterministyczna i w zasadzie odwracalna (JATS wydawcy zachowuje oryginalne znaki), więc naprawa leży po stronie NCBI: zachować Unicode albo udokumentować normalizację, by narzędzia downstream mogły ją uwzględnić. Usuwanie odstępów w OpenAlex to **właściwość strukturalna formatu**: indeks odwrócony w ogóle nie reprezentuje odstępów, więc żadna staranna rekonstrukcja ich nie odtworzy, a naprawa jest architektoniczna albo przynajmniej jawnym zastrzeżeniem. Dla konsumenta sprowadza się to do konkretu: interpunkcję typograficzną brać z Crossref lub Semantic Scholar, matematykę i grekę z dowolnego z czterech, a odstępy z żadnego źródła opartego na indeksie odwróconym.

### 4.4 Konsekwencje dla naukometrii pisania wspomaganego przez AI

Najmocniejsza implikacja dotyczy literatury wnioskującej o pisaniu wspomaganym przez AI z tekstu abstraktów: sygnał na poziomie znaku jest tak wierny, jak serwujące go API. Em-dash, marker, którego wzrost raportowano (Keck 2025), przeżywa w ~1% kwalifikujących się abstraktów PubMedu, 27% OpenAlex i 96% Crossref; pomiar jego częstości w PubMedzie mierzy więc politykę NCBI nie mniej niż prozę autorów. Markery leksykalne Kobaka i wsp. (2025), będące pełnymi słowami, są odporne, ale każdy sygnał na poziomie znaku musi być zwalidowany względem polityki serwującego API, zanim odczyta się go jako sygnał autorstwa. Wniosek dodatkowy z danych per-znak: en-dash, dziesięciokrotnie częstszy i napędzany zakresami, jest konwencją dziedzinową, nie śladem AI, i musi być wykluczony z sygnału opartego na kreskach. Konkretny przykład tej konsekwencji to praca towarzysząca autora (Czuma 2026), w której pomiar sygnału myślnika wymagał odejścia od PubMedu (zero myślników) na rzecz wiernego XML z medRxiv.

### 4.5 Konsekwencje dla korpusów i wyszukiwania oraz pozycja względem wcześniejszych prac

Trzy konsekwencje działają na poziomie infrastruktury. Po pierwsze, korpusy z abstraktów Crossref niosą **bias selekcyjny skorelowany z wydawcą**: skoro Elsevier i ACS nie deponują, korpus pomija całych wydawców i dziedzin nielosowo (zgodne z Kramer 2024; Crossref; wkładem jest kwantyfikacja w PMC OA 2024 i powiązanie z wiernością znakową). Po drugie, ta sama praca z dwóch API daje **różne tokeny i embeddingi**, co rzutuje na deduplikację, wyszukiwanie semantyczne i odtwarzalność benchmarków; rozbieżność bajtowa jest pewna, behawioralna nie. Po trzecie, **dopasowanie dosłowne** (gazetteery, słowniki, regex, dedup po haszu) łamie się przy podmianie, inaczej niż wyszukiwarki dla ludzi, które tu pominięto. Względem wcześniejszych prac: luka Crossref i utrata whitespace w OpenAlex to kwantyfikacje zjawisk znanych jakościowo (Kramer 2024; dokumentacja OpenAlex; arXiv:2512.16434), a porównania międzybazowe dotyczyły typów dokumentów i kompletności metadanych (arXiv:2406.15154), nie wierności znakowej; nowe są normalizacja PubMedu i integrujący prerejestrowany audyt czterech API względem wspólnego JATS.

### 4.6 Nota metodologiczna: audytor w erze AI

Audyt mechanizmu ilustruje ten sam motyw od środka. Nasz zarejestrowany protokół mówił o „audytorze zaślepionym na źródło" i wewnątrzsędziowskim współczynniku rzetelności, nie precyzując, że audytor ma być człowiekiem, bo do niedawna słowo „audytor" nie miało innego desygnatu. Tutaj człowiek jest nie tyle zastępowalny, ile strukturalnie nieprzystosowany: znaki będące przedmiotem audytu to z definicji te, których człowiek nie odróżnia wzrokowo. Model językowy operujący na punktach kodowych, a nie na renderowanych glifach, jest właściwym narzędziem. Zamiana modelu na domyślnie zakładanego człowieka jest więc odstępstwem, które nie jest odstępstwem: litera zarejestrowanego tekstu zostaje spełniona, a zamiana jest ulepszeniem metodologicznym, nie kompromisem. Wniosek ogólny: terminy „audytor", „koder", „sędzia" wymagają dziś jawnego desygnatu, bo ich domyślne odczytanie przestało być jednoznaczne — to ten sam przesuw, na poziomie metody, który praca dokumentuje na poziomie tekstu.

### 4.7 Czego ta praca NIE twierdzi

Trzy granice chronią argument. Nie twierdzi, że normalizacja psuje wykrywanie plagiatu: systemy podobieństwa dopasowują frazowe odciski na poziomie słów, z usunięciem słów pospolitych, więc podmiana interpunkcji ich nie dotyka, a wręcz sprzyja odporności. Nie twierdzi utraty recall w wyszukiwarkach dla ludzi, których obsługa interpunkcji jest złożona i zapewne częściowo znormalizowana; deklarowana szkoda dla dopasowania dosłownego ogranicza się do operacji programatycznych. I nie twierdzi pogorszenia kognicji modeli foundation: zjawisko udokumentowano na poziomie infrastruktury, a ewentualny wpływ na trafność zadań to osobny eksperyment.

### 4.8 Ograniczenia

Po pierwsze, JATS jest sufitem, nie manuskryptem: skład u wydawcy może normalizować znaki, zanim powstanie JATS, więc JATS ogranicza dostępny downstream zasób Unicode, a nie odtwarza klawiszologii autora; ponieważ wszystkie cztery API porównuje się z tym samym JATS, porównania międzyAPI pozostają nienaruszone. Po drugie, populacją jest podzbiór PMC OA za 2024 r., nie cała literatura biomedyczna. Po trzecie, niedeponowanie do Crossref jest prawdopodobnie nieignorowalne (koreluje z wydawcą), dlatego ogranicza się je przedziałami Manskiego zamiast imputować. Po czwarte, wewnątrzsędziowska κ = 1,000 odzwierciedla determinizm zadania, nie ludzką rzetelność; o odporności między sędziami mówi dopiero eksploracyjny panel międzymodelowy (κ Fleissa = 0,977).

### 4.9 Dalsze prace

Naturalne następne kroki są czasowe (czy normalizacja PubMedu jest stabilna wobec zmian polityki ingestii?), upstream (jak często autorzy uprzedzają Unicode zapisem ASCII już w manuskrypcie, oddzielając konwencję autorską od straty w pipelinie) oraz behawioralne (czy udowodniona rozbieżność reprezentacji przekłada się na mierzalne różnice w wyszukiwaniu lub wyjściu modelu, otwarte pytanie z §4.2). Na osobne potraktowanie zasługuje też luka deponowania w Crossref jako samodzielne zjawisko pokryciowe.

---

## 5. Dostępność danych i kodu

Kod udostępnia się na licencji MIT; dane oraz wersjonowany snapshot zamrożonego kodu zostaną zarchiwizowane w Zenodo z numerem DOI **w momencie publikacji** (snapshot operatu PMC OA jest w międzyczasie zachowany prywatnie, na wypadek spodziewanego wygaśnięcia operatu). Prerejestracja: osf.io/zjevr. Wszystkie seedy (20260603) oraz data zamrożonego snapshotu API (2026-06-04) są zadeklarowane. Autor jedyny: Przemysław Czuma.

---

## 6. Bibliografia (robocza)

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

Dokumentacja formatów (Crossref deposit schema, Semantic Scholar/S2ORC, znakowanie JATS/PMC) oraz pełny zamrożony zestaw: zob. synteza bibliografii P1.


---

## Suplement S1. Pełne pokrycie abstraktów Crossref według grupy wydawcy

Pełna wersja Tabeli 2b (wszystkie grupy w próbie N=4000). Grupa wydawcy wg pola `member`/`publisher` Crossref; grupy poniżej 2% połączono w „Other”. Analiza opisowa/eksploracyjna.

| Grupa wydawcy | n | Pokrycie |
|---|---:|---:|
| Springer Science and Business Media LLC | 1042 | 75.0% |
| MDPI AG | 748 | 100.0% |
| Other | 659 | 61.8% |
| Elsevier BV | 360 | 0.0% |
| Frontiers Media SA | 287 | 100.0% |
| Wiley | 218 | 99.1% |
| Oxford University Press (OUP) | 146 | 100.0% |
| Public Library of Science (PLoS) | 142 | 100.0% |
| Ovid Technologies (Wolters Kluwer Health) | 117 | 96.6% |
| American Chemical Society (ACS) | 105 | 0.0% |
| SAGE Publications | 93 | 100.0% |
| openRxiv | 83 | 100.0% |
