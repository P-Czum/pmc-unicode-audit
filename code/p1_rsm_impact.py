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


def norm_ascii(s):
    """Normalizacja „naiwna”: małe litery, usunięcie interpunkcji ASCII, zwinięcie białych znaków ASCII."""
    return ascii_ws(s.lower().translate(_ASCII_PUNCT))


def norm_unicode(s):
    """Normalizacja świadoma Unicode: NFKC, małe litery, usunięcie całej interpunkcji (kategoria P), zwinięcie białych znaków."""
    s = unicodedata.normalize("NFKC", s).lower()
    s = "".join(ch for ch in s if not unicodedata.category(ch).startswith("P"))
    return " ".join(s.split())


def norm_doi(s):
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", s.strip().lower())


TAG = re.compile(r"<[a-zA-Z/][^>]*>")


def lev(a, b):
    """Znormalizowane podobieństwo Levenshteina tytułów: małe litery, zwinięte białe znaki ASCII."""
    return Levenshtein.normalized_similarity(ascii_ws(a.lower()), ascii_ws(b.lower()))


RULES = [
    ("exact", "Exact string", lambda a, b: a == b),
    ("ascii_norm", "ASCII normalization", lambda a, b: norm_ascii(a) == norm_ascii(b)),
    ("unicode_norm", "Unicode-aware normalization", lambda a, b: norm_unicode(a) == norm_unicode(b)),
    ("unicode_notags", "Unicode-aware normalization, markup tags removed",
     lambda a, b: norm_unicode(TAG.sub(" ", a)) == norm_unicode(TAG.sub(" ", b))),
    ("fuzzy95", "Levenshtein similarity >= 0.95", lambda a, b: lev(a, b) >= 0.95),
    ("fuzzy90", "Levenshtein similarity >= 0.90", lambda a, b: lev(a, b) >= 0.90),
]


def analysis_a(cache):
    rows, paper = [], {key: 0 for key, _, _ in RULES}
    n_paper = 0
    per_pair = {p: {"n": 0, **{key: 0 for key, _, _ in RULES}} for p in itertools.combinations(APIS, 2)}
    records, rescued = [], {p: collections.Counter() for p in per_pair}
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
    for rec in cache.values():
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
    # diagnostyka: tytuły zakończone kropką (PubMed dopisuje kropkę)
    period = {s: [0, 0] for s in APIS}
    for rec in cache.values():
        for s in APIS:
            v = rec["title"].get(s)
            if v and v.strip():
                period[s][1] += 1
                period[s][0] += v.strip().endswith(".")
    return rows, doi, oa, records, chars, period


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
    return out, records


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
    return out, records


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

    a_rows, doi, oa, a_rec, a_chars, period = analysis_a(cache)
    b_rows, b_rec = analysis_b(cache)
    c_rows, c_rec = analysis_c(cache)

    # kontrola z analizą zarejestrowaną: mianowniki RQ1a i liczba abstraktów JATS z myślnikiem
    b_n = {(r["class"], r["api"]): r["n"] for r in b_rows}
    assert b_n[("typographic punctuation", "PubMed")] == 2113, b_n
    assert b_n[("special whitespace", "OpenAlex")] == 1085, b_n
    assert c_rows[0]["with_em_dash"] == 104, c_rows[0]

    write_csv("p1_rsm_dedup_titles.csv", a_rows)
    write_csv("p1_rsm_phrase_retrieval.csv", b_rows)
    write_csv("p1_rsm_emdash_marker.csv", c_rows)
    write_csv("p1_rsm_dedup_chars.csv", a_chars)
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
    L += ["",
          f"DOI in the PubMed record (retrieved by PMID): present {pct(doi['present'], doi['n'])}; "
          f"equal to the PMC DOI as served {pct(doi['raw_equal'], doi['n'])}; "
          f"equal after lower-casing and removing the resolver prefix {pct(doi['norm_equal'], doi['n'])}.",
          f"DOI as served by OpenAlex vs Crossref (both retrieved by DOI): equal as served {pct(oa['raw_equal'], oa['n'])}; "
          f"equal after normalization {pct(oa['norm_equal'], oa['n'])}.",
          "Titles ending with a period: " + "; ".join(f"{LABEL[s]} {pct(k, n)}" for s, (k, n) in period.items()) + ".", "",
          "## B. Literal phrase retrieval: reference phrase found in the API abstract", "",
          f"Phrase = first character of the class in the JATS abstract with {WINDOW} characters on each side.", "",
          "| Class | API | Phrase as in reference | Phrase typed in ASCII | Both sides folded to ASCII |",
          "|---|---|---|---|---|"]
    for r in b_rows:
        L.append(f"| {r['class']} | {r['api']} | {pct(r['literal_found'], r['n'])} | "
                 f"{pct(r['ascii_query_found'], r['n'])} | {pct(r['both_folded_found'], r['n'])} |")
    L += ["", "## C. Em dash (U+2014) prevalence as seen through each source", "",
          "| Source | Abstracts with an em dash | Ratio to reference |", "|---|---|---|"]
    for r in c_rows:
        L.append(f"| {r['source']} | {pct(r['with_em_dash'], r['abstracts'])} | {r['ratio_to_reference']:.2f} |")
    L += ["", "## A (diagnostic). Characters that differ in title pairs matched only by the Unicode-aware rule", "",
          "| Pair | Pairs matched only by the Unicode-aware rule | Most frequent differing characters (pairs) |",
          "|---|---|---|"]
    for pair in dict.fromkeys(r["pair"] for r in a_chars):
        rr = [r for r in a_chars if r["pair"] == pair]
        L.append(f"| {pair} | {rr[0]['pairs_matched_only_by_unicode_rule']} | "
                 + "; ".join(f"{r['codepoint']} {r['name'].lower()} ({r['pairs']})" for r in rr[:5]) + " |")
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
