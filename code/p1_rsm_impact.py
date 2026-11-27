#!/usr/bin/env python3
"""
P1 — analizy skutków dla syntezy dowodów. EKSPLORACYJNE, NIEPREREJESTROWANE.

Uruchomienie (jedno polecenie):
    python code/p1_rsm_impact.py            # czyta cache tekstów, jeśli istnieje
    python code/p1_rsm_impact.py --rebuild  # odtwarza cache z surowych odpowiedzi (kilka minut)

A. Duplikaty: ten sam artykuł w dwóch API — czy tytuły pozwalają rozpoznać parę?
B. Fraza dosłowna: czy fragment abstraktu odniesienia (JATS) ze znakiem danej klasy
   da się znaleźć dosłownie w abstrakcie z API?
C. Myślnik jako marker: odsetek abstraktów z U+2014 widziany przez każde źródło.

Wejście: data/raw/p1_run/<PMCID>/ (zamrożony snapshot 2026-06-04), data/processed/p1_sample.json.
Ekstrakcja abstraktów: zamrożony p1_extract_v1 (bez zmian).
Wyjście: results/tables/p1_rsm_*.csv, results/p1_rsm_impact_results.md.
"""
import collections
import csv
import io
import itertools
import json
import re
import string
import sys
import unicodedata
from pathlib import Path

from lxml import etree
from rapidfuzz.distance import Levenshtein
from statsmodels.stats.proportion import proportion_confint

import p1_extract_v1 as X

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "p1_run"
PROCESSED = ROOT / "data" / "processed"
TABLES = ROOT / "results" / "tables"
CACHE = PROCESSED / "p1_rsm_text_cache.json"
REPORT = ROOT / "results" / "p1_rsm_impact_results.md"

APIS = ["pubmed", "crossref", "openalex", "s2"]
LABEL = {"jats": "PMC JATS (reference)", "pubmed": "PubMed", "crossref": "Crossref",
         "openalex": "OpenAlex", "s2": "Semantic Scholar"}
EM_DASH = "—"
WINDOW = 20  # znaków po każdej stronie znaku w analizie B

# Klasy 1 (typografia) i 5 (specjalne spacje) wraz z odpowiednikiem ASCII z zamrożonego instrumentu
with open(X.CODEPOINTS_CSV, encoding="utf-8", newline="") as _f:
    _rows = [r for r in csv.DictReader(_f) if r["class_id"] in ("1", "5")]
CLASS_CHARS = {1: {r["char"] for r in _rows if r["class_id"] == "1"},
               5: {r["char"] for r in _rows if r["class_id"] == "5"}}
FOLD = str.maketrans({r["char"]: (r["ascii_fallback"] or " ") for r in _rows})
CLASS_NAME = {1: "typographic punctuation", 5: "special whitespace"}


# ---------- cache tekstów ----------
def _json(path):
    try:
        return json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError):
        return None


def _pubmed_title_doi(xml):
    root = etree.fromstring(xml, parser=etree.XMLParser(recover=True, huge_tree=True))
    if root is None:
        return None, None
    t = root.find(".//{*}ArticleTitle")
    title = "".join(t.itertext()) if t is not None else None
    d = root.find(".//{*}PubmedData/{*}ArticleIdList/{*}ArticleId[@IdType='doi']")
    return title, (d.text if d is not None else None)


def build_cache():
    sample = json.loads((PROCESSED / "p1_sample.json").read_text(encoding="utf-8"))
    cache = {}
    for i, rec in enumerate(sample, 1):
        d = RAW / rec["pmcid"]
        title, abstract, doi = {}, {}, {"sample": rec.get("doi")}
        jats = (d / "jats.xml").read_bytes()
        abstract["jats"] = X.extract_jats(jats)[0]
        pm = (d / "pubmed.xml").read_bytes() if (d / "pubmed.xml").exists() else None
        if pm:
            abstract["pubmed"] = X.extract_pubmed(pm)
            title["pubmed"], doi["pubmed"] = _pubmed_title_doi(pm)
        cr = (_json(d / "crossref.json") or {}).get("message") or {}
        abstract["crossref"] = X.extract_crossref(cr.get("abstract"))
        title["crossref"] = (cr.get("title") or [None])[0]
        doi["crossref"] = cr.get("DOI")
        oa = _json(d / "openalex.json") or {}
        abstract["openalex"] = X.reconstruct_openalex(oa.get("abstract_inverted_index"))
        title["openalex"] = oa.get("title")
        doi["openalex"] = oa.get("doi")
        s2 = _json(d / "s2.json") or {}
        abstract["s2"] = X.extract_s2(s2.get("abstract"))
        title["s2"] = s2.get("title")
        cache[rec["pmcid"]] = {"title": title, "abstract": abstract, "doi": doi}
        if i % 500 == 0:
            print(f"  cache {i}/{len(sample)}", flush=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    return cache


# ---------- narzędzia ----------
def wilson(k, n):
    lo, hi = proportion_confint(k, n, alpha=0.05, method="wilson")
    return lo, hi


def pct(k, n):
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * k / n:.1f}%; {100 * lo:.1f}–{100 * hi:.1f})"


def ascii_ws(s):
    """Zwija ciągi białych znaków ASCII do jednej spacji; specjalne spacje Unicode zostają."""
    return re.sub(r"[ \t\r\n]+", " ", s).strip()


# ---------- A. duplikaty ----------
_ASCII_PUNCT = str.maketrans("", "", string.punctuation)
TAG = re.compile(r"<[a-zA-Z/][^>]*>")
ENTITY = re.compile(r"&(?:[a-zA-Z]+|#\d+|#x[0-9a-fA-F]+);")


def norm_ascii(s):
    """Normalizacja „naiwna”: małe litery, usunięcie interpunkcji ASCII (string.punctuation), zwinięcie białych znaków ASCII."""
    return ascii_ws(s.lower().translate(_ASCII_PUNCT))


def norm_unicode(s):
    """Normalizacja świadoma Unicode: NFKC, małe litery, usunięcie całej interpunkcji (kategoria P), zwinięcie białych znaków."""
    s = unicodedata.normalize("NFKC", s).lower()
    s = "".join(ch for ch in s if not unicodedata.category(ch).startswith("P"))
    return " ".join(s.split())


def no_tags(s):
    """Usuwa znaczniki bez wstawiania spacji: „CO<sub>2</sub>” -> „CO2”, tak jak wygląda tytuł podany bez znaczników.
    (Wersja z 27.11.2026 wstawiała spację i zawyżała liczbę niedopasowań; poprawione po niezależnej recenzji.)"""
    return TAG.sub("", s)


def norm_doi(s):
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", s.strip().lower())


def lev(a, b):
    """Znormalizowane podobieństwo Levenshteina tytułów: małe litery, zwinięte białe znaki ASCII."""
    return Levenshtein.normalized_similarity(ascii_ws(a.lower()), ascii_ws(b.lower()))


RULES = [
    ("exact", "Exact string", lambda a, b: a == b),
    ("ascii_norm", "ASCII normalization", lambda a, b: norm_ascii(a) == norm_ascii(b)),
    ("ascii_notags", "ASCII normalization, markup tags removed",
     lambda a, b: norm_ascii(no_tags(a)) == norm_ascii(no_tags(b))),
    ("unicode_norm", "Unicode-aware normalization", lambda a, b: norm_unicode(a) == norm_unicode(b)),
    ("unicode_notags", "Unicode-aware normalization, markup tags removed",
     lambda a, b: norm_unicode(no_tags(a)) == norm_unicode(no_tags(b))),
    ("fuzzy95", "Levenshtein similarity >= 0.95", lambda a, b: lev(a, b) >= 0.95),
    ("fuzzy90", "Levenshtein similarity >= 0.90", lambda a, b: lev(a, b) >= 0.90),
]


def analysis_a(cache):
    rows, paper = [], {key: 0 for key, _, _ in RULES}
    n_paper = 0
    per_pair = {p: {"n": 0, **{key: 0 for key, _, _ in RULES}} for p in itertools.combinations(APIS, 2)}
    records, rescued = [], {p: collections.Counter() for p in per_pair}
    unrelated = collections.Counter()      # tytuł niepodobny do tytułów ze wszystkich pozostałych API
    residual = collections.Counter()       # prace nadal niedopasowane po regule unicode_notags: cechy tytułów
    for pmcid, rec in cache.items():
        t = {s: rec["title"].get(s) for s in APIS}
        t = {s: v for s, v in t.items() if v and v.strip()}
        if len(t) < 2:
            continue
        n_paper += 1
        missed_any = {key: False for key, _, _ in RULES}
        for a, b in itertools.combinations(APIS, 2):
            if a in t and b in t:
                per_pair[(a, b)]["n"] += 1
                flags = {"pmcid": pmcid, "api_a": a, "api_b": b}
                for key, _, fn in RULES:
                    miss = not fn(t[a], t[b])
                    flags[f"{key}_missed"] = int(miss)
                    if miss:
                        per_pair[(a, b)][key] += 1
                        missed_any[key] = True
                records.append(flags)
                # para rozpoznana dopiero przez normalizację Unicode: którymi znakami różnią się tytuły
                if flags["ascii_norm_missed"] and not flags["unicode_norm_missed"]:
                    rescued[(a, b)]["n"] += 1
                    ca, cb = collections.Counter(t[a]), collections.Counter(t[b])
                    for ch in set((ca - cb) | (cb - ca)):
                        if ord(ch) > 127:
                            rescued[(a, b)][ch] += 1
        for key in missed_any:
            paper[key] += missed_any[key]
        odd = None
        for s in t:
            others = [o for o in t if o != s]
            if (len(others) >= 2 and all(lev(t[s], t[o]) < 0.5 for o in others)
                    and all(lev(t[x], t[y]) >= 0.5 for x, y in itertools.combinations(others, 2))):
                unrelated[s] += 1
                odd = s
        if missed_any["unicode_notags"]:
            residual["papers"] += 1
            residual["unrelated_title"] += odd is not None
            residual["byte_order_mark"] += any("﻿" in v for v in t.values())
            residual["html_entity"] += any(ENTITY.search(v) for v in t.values())
    for (a, b), d in per_pair.items():
        row = {"pair": f"{LABEL[a]} – {LABEL[b]}", "n_pairs": d["n"]}
        for key, _, _ in RULES:
            lo, hi = wilson(d[key], d["n"])
            row[f"{key}_missed"] = d[key]
            row[f"{key}_pct"] = round(100 * d[key] / d["n"], 2)
            row[f"{key}_lo"] = round(100 * lo, 2)
            row[f"{key}_hi"] = round(100 * hi, 2)
        rows.append(row)
    row = {"pair": "Any pair (per paper)", "n_pairs": n_paper}
    for key, _, _ in RULES:
        lo, hi = wilson(paper[key], n_paper)
        row[f"{key}_missed"] = paper[key]
        row[f"{key}_pct"] = round(100 * paper[key] / n_paper, 2)
        row[f"{key}_lo"] = round(100 * lo, 2)
        row[f"{key}_hi"] = round(100 * hi, 2)
    rows.append(row)

    # identyfikator: DOI w rekordzie PubMed (pobranym po PMID) wobec DOI z PMC
    doi = {"n": 0, "present": 0, "raw_equal": 0, "norm_equal": 0}
    oa = {"n": 0, "raw_equal": 0, "norm_equal": 0}
    period = {s: [0, 0] for s in APIS}   # tytuły zakończone kropką
    for rec in cache.values():
        for s in APIS:
            v = rec["title"].get(s)
            if v and v.strip():
                period[s][1] += 1
                period[s][0] += v.strip().endswith(".")
        ref = rec["doi"].get("sample")
        if not ref:
            continue
        if "pubmed" in rec["title"]:
            doi["n"] += 1
            pm = rec["doi"].get("pubmed")
            if pm:
                doi["present"] += 1
                doi["raw_equal"] += pm == ref
                doi["norm_equal"] += norm_doi(pm) == norm_doi(ref)
        o, c = rec["doi"].get("openalex"), rec["doi"].get("crossref")
        if o and c:
            oa["n"] += 1
            oa["raw_equal"] += o == c
            oa["norm_equal"] += norm_doi(o) == norm_doi(c)
    chars = []
    for (a, b), cnt in rescued.items():
        n = cnt.pop("n", 0)
        for ch, k in cnt.most_common():
            chars.append({"pair": f"{LABEL[a]} – {LABEL[b]}", "pairs_matched_only_by_unicode_rule": n,
                          "codepoint": f"U+{ord(ch):04X}", "name": unicodedata.name(ch, "?"), "pairs": k})
    diag = {"n_papers": n_paper, "doi": doi, "oa": oa, "period": period,
            "unrelated": dict(unrelated), "residual": dict(residual)}
    return rows, records, chars, diag


# ---------- B. fraza dosłowna ----------
def analysis_b(cache):
    out, records = [], []
    for cls in (1, 5):
        for s in APIS:
            n = lit = typed = both = 0
            for pmcid, rec in cache.items():
                ref, api = rec["abstract"].get("jats"), rec["abstract"].get(s)
                if not X.is_eligible(ref) or not X.is_eligible(api):
                    continue
                ref = ascii_ws(ref)
                pos = [i for i, ch in enumerate(ref) if ch in CLASS_CHARS[cls]]
                if not pos:
                    continue
                i = pos[0]
                phrase = ref[max(0, i - WINDOW): i + WINDOW + 1]
                api = ascii_ws(api)
                folded_phrase = ascii_ws(phrase.translate(FOLD))
                f = (phrase in api, folded_phrase in api, folded_phrase in ascii_ws(api.translate(FOLD)))
                n += 1
                lit += f[0]
                typed += f[1]
                both += f[2]
                records.append({"pmcid": pmcid, "class": CLASS_NAME[cls], "api": s, "literal_found": int(f[0]),
                                "ascii_query_found": int(f[1]), "both_folded_found": int(f[2])})
            row = {"class": CLASS_NAME[cls], "api": LABEL[s], "n": n}
            for key, k in (("literal", lit), ("ascii_query", typed), ("both_folded", both)):
                lo, hi = wilson(k, n)
                row[f"{key}_found"] = k
                row[f"{key}_pct"] = round(100 * k / n, 2)
                row[f"{key}_lo"] = round(100 * lo, 2)
                row[f"{key}_hi"] = round(100 * hi, 2)
            out.append(row)
    # czy jedna pisownia frazy działa we wszystkich źródłach naraz (typografia)
    by_paper = collections.defaultdict(dict)
    for r in records:
        if r["class"] == CLASS_NAME[1]:
            by_paper[r["pmcid"]][r["api"]] = r
    across = {}
    for name, group in (("all_four", APIS), ("pubmed_crossref", ["pubmed", "crossref"])):
        papers = [p for p in by_paper.values() if all(s in p for s in group)]
        lit = sum(all(p[s]["literal_found"] for s in group) for p in papers)
        typed = sum(all(p[s]["ascii_query_found"] for s in group) for p in papers)
        either = sum(all(p[s]["literal_found"] for s in group) or all(p[s]["ascii_query_found"] for s in group)
                     for p in papers)
        across[name] = {"papers": len(papers), "literal_in_all": lit, "ascii_in_all": typed,
                        "no_spelling_in_all": len(papers) - either}
    return out, records, across


# ---------- C. myślnik jako marker ----------
def analysis_c(cache):
    out, records = [], []
    ref_rate = None
    for s in ["jats"] + APIS:
        texts = {pmcid: rec["abstract"].get(s) for pmcid, rec in cache.items()}
        texts = {pmcid: t for pmcid, t in texts.items() if X.is_eligible(t)}
        records += [{"pmcid": pmcid, "source": s, "has_em_dash": int(EM_DASH in t)} for pmcid, t in texts.items()]
        k, n = sum(EM_DASH in t for t in texts.values()), len(texts)
        lo, hi = wilson(k, n)
        rate = k / n
        if s == "jats":
            ref_rate = rate
        out.append({"source": LABEL[s], "abstracts": n, "with_em_dash": k,
                    "pct": round(100 * rate, 2), "lo": round(100 * lo, 2), "hi": round(100 * hi, 2),
                    "ratio_to_reference": round(rate / ref_rate, 3)})
    # te same abstrakty: z abstraktów odniesienia z myślnikiem, w ilu API go zachowało
    have = {r["pmcid"] for r in records if r["source"] == "jats" and r["has_em_dash"]}
    paired = []
    for s in APIS:
        rr = [r for r in records if r["source"] == s and r["pmcid"] in have]
        k, n = sum(r["has_em_dash"] for r in rr), len(rr)
        lo, hi = wilson(k, n)
        paired.append({"api": LABEL[s], "reference_abstracts_with_em_dash": len(have), "returned": n, "kept": k,
                       "pct": round(100 * k / n, 2), "lo": round(100 * lo, 2), "hi": round(100 * hi, 2)})
    return out, records, paired


# ---------- D. PubMed × typografia według wydawcy (opisowo, na danych zarejestrowanych) ----------
def analysis_d():
    import pandas as pd
    df = pd.read_csv(PROCESSED / "p1_matrix_long.csv",
                     usecols=["pmcid", "publisher", "source", "class_id", "jats_present", "source_present", "source_eligible"])
    df = df[(df["source"] == "pubmed") & (df["class_id"] == 1)]
    g = df.groupby(["pmcid", "publisher"], dropna=False).agg(j=("jats_present", "max"), p=("source_present", "max"),
                                                              e=("source_eligible", "max")).reset_index()
    g = g[(g["j"] == 1) & (g["e"] == 1)]
    pub = g.groupby("publisher", dropna=False).agg(n=("p", "size"), kept=("p", "sum")).sort_values("n", ascending=False)
    return {"eligible": int(len(g)), "kept": int(g["p"].sum()), "publishers": int(len(pub)),
            "publishers_with_kept": int((pub["kept"] > 0).sum()), "max_kept_by_one_publisher": int(pub["kept"].max()),
            "largest": [(str(i), int(r["kept"]), int(r["n"])) for i, r in pub.head(6).iterrows()]}


# ---------- zapis ----------
def write_csv(name, rows, folder=TABLES):
    path = folder / name
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return path


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    if "--rebuild" in sys.argv or not CACHE.exists():
        print("Buduję cache tekstów z surowych odpowiedzi…", flush=True)
        cache = build_cache()
    else:
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    assert len(cache) == 4000, len(cache)

    a_rows, a_rec, a_chars, diag = analysis_a(cache)
    b_rows, b_rec, across = analysis_b(cache)
    c_rows, c_rec, c_paired = analysis_c(cache)
    pub = analysis_d()

    # kontrola z analizą zarejestrowaną: mianowniki RQ1a, liczba abstraktów JATS z myślnikiem, komórka PubMed × typografia
    b_n = {(r["class"], r["api"]): r["n"] for r in b_rows}
    assert b_n[("typographic punctuation", "PubMed")] == 2113, b_n
    assert b_n[("special whitespace", "OpenAlex")] == 1085, b_n
    assert c_rows[0]["with_em_dash"] == 104, c_rows[0]
    assert (pub["kept"], pub["eligible"]) == (12, 2113), pub

    write_csv("p1_rsm_dedup_titles.csv", a_rows)
    write_csv("p1_rsm_phrase_retrieval.csv", b_rows)
    write_csv("p1_rsm_emdash_marker.csv", c_rows)
    write_csv("p1_rsm_emdash_paired.csv", c_paired)
    write_csv("p1_rsm_dedup_chars.csv", a_chars)
    doi, oa, period = diag["doi"], diag["oa"], diag["period"]
    summary = {"dedup": {k: diag[k] for k in ("n_papers", "doi", "oa", "period", "unrelated", "residual")},
               "phrase_across_sources": across, "pubmed_typographic_by_publisher": pub}
    (TABLES / "p1_rsm_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    # dane per rekord (bez tekstu): każdą liczbę z tabel da się z nich przeliczyć
    write_csv("p1_rsm_dedup_pairs.csv", a_rec, PROCESSED)
    write_csv("p1_rsm_phrase_records.csv", b_rec, PROCESSED)
    write_csv("p1_rsm_emdash_records.csv", c_rec, PROCESSED)

    L = ["# P1 — exploratory impact analyses (not preregistered)", "",
         "Generated by `code/p1_rsm_impact.py` from the frozen snapshot of 4 June 2026 (N = 4,000).",
         "Cells: count/denominator (percent; 95% Wilson CI).", "",
         "## A. Duplicate detection by title: pairs NOT recognized as the same paper", "",
         "| Pair | " + " | ".join(lab for _, lab, _ in RULES) + " |",
         "|---|" + "---|" * len(RULES)]
    for r in a_rows:
        L.append(f"| {r['pair']} | " + " | ".join(pct(r[f"{k}_missed"], r["n_pairs"]) for k, _, _ in RULES) + " |")
    res = diag["residual"]
    L += ["",
          f"DOI in the PubMed record (retrieved by PMID): present {pct(doi['present'], doi['n'])}; "
          f"equal to the PMC DOI as served {pct(doi['raw_equal'], doi['n'])}; "
          f"equal after lower-casing and removing the resolver prefix {pct(doi['norm_equal'], doi['n'])}.",
          f"DOI as served by OpenAlex vs Crossref (both retrieved by DOI): equal as served {pct(oa['raw_equal'], oa['n'])}; "
          f"equal after normalization {pct(oa['norm_equal'], oa['n'])}.",
          "Titles ending with a period: " + "; ".join(f"{LABEL[s]} {pct(k, n)}" for s, (k, n) in period.items()) + ".",
          "Title unrelated to the titles from all other APIs (similarity < 0.5 to each, while the others agree): "
          + "; ".join(f"{LABEL[s]} {pct(k, diag['n_papers'])}" for s, k in diag["unrelated"].items()) + ".",
          f"Papers still unmatched after Unicode-aware normalization with tags removed: {res.get('papers', 0)}; of these, "
          f"an unrelated title in {res.get('unrelated_title', 0)}, a byte order mark (U+FEFF) in a title in "
          f"{res.get('byte_order_mark', 0)}, an HTML entity in a title in {res.get('html_entity', 0)}.", "",
          "## B. Literal phrase retrieval: reference phrase found in the API abstract", "",
          f"Phrase = first character of the class in the JATS abstract with {WINDOW} characters on each side.", "",
          "| Class | API | Phrase as in reference | Phrase typed in ASCII | Both sides folded to ASCII |",
          "|---|---|---|---|---|"]
    for r in b_rows:
        L.append(f"| {r['class']} | {r['api']} | {pct(r['literal_found'], r['n'])} | "
                 f"{pct(r['ascii_query_found'], r['n'])} | {pct(r['both_folded_found'], r['n'])} |")
    for name, lab in (("all_four", "all four APIs"), ("pubmed_crossref", "PubMed and Crossref")):
        x = across[name]
        L += ["", f"Typographic punctuation, papers with an abstract from {lab}: {x['papers']}; phrase as in reference found "
                  f"in all of them: {x['literal_in_all']}; phrase typed in ASCII found in all of them: {x['ascii_in_all']}; "
                  f"neither spelling found in all of them: {pct(x['no_spelling_in_all'], x['papers'])}."]
    L += ["", "## C. Em dash (U+2014) prevalence as seen through each source", "",
          "| Source | Abstracts with an em dash | Ratio to reference |", "|---|---|---|"]
    for r in c_rows:
        L.append(f"| {r['source']} | {pct(r['with_em_dash'], r['abstracts'])} | {r['ratio_to_reference']:.2f} |")
    L += ["", "Of the reference abstracts with an em dash, kept by each API (among abstracts the API returned): "
          + "; ".join(f"{r['api']} {pct(r['kept'], r['returned'])}" for r in c_paired) + "."]
    L += ["", "## A (diagnostic). Characters that differ in title pairs matched only by the Unicode-aware rule", "",
          "| Pair | Pairs matched only by the Unicode-aware rule | Most frequent differing characters (pairs) |",
          "|---|---|---|"]
    for pair in dict.fromkeys(r["pair"] for r in a_chars):
        rr = [r for r in a_chars if r["pair"] == pair]
        L.append(f"| {pair} | {rr[0]['pairs_matched_only_by_unicode_rule']} | "
                 + "; ".join(f"{r['codepoint']} {r['name'].lower()} ({r['pairs']})" for r in rr[:5]) + " |")
    L += ["", "## D. PubMed × typographic punctuation by publisher (descriptive, registered data)", "",
          f"Eligible abstracts: {pub['eligible']}; preserved: {pub['kept']}; publishers: {pub['publishers']}; publishers with at "
          f"least one preserved abstract: {pub['publishers_with_kept']}; most preserved abstracts for one publisher: "
          f"{pub['max_kept_by_one_publisher']}. Largest publishers (preserved/eligible): "
          + "; ".join(f"{n} {k}/{m}" for n, k, m in pub["largest"]) + "."]
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
