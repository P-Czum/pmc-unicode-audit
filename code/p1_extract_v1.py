#!/usr/bin/env python3
"""
P1 „Normalizacja" — ZAMROŻONY ekstraktor abstraktów + detekcja codepointów (v1).
Pre-rejestracja OSF. Deterministyczny: te same wejścia -> identyczne wyjścia.
Reguły zgodne z docs/planning/p1_methodology_v3.md (v3.2) i docs/planning/p1_codepoint_list.md.

Źródła abstraktu:
  - JATS (PMC efetch db=pmc): main <abstract> w <article-meta>, BEZ <trans-abstract>;
    structured-abstract z <title>/<label> INCLUDED (C-3); MathML <mml:*> NIE liczony jako tekst;
    <sup>/<sub> strukturalne liczone OSOBNO (RQ4) ale ich tekst wchodzi do abstraktu.
  - PubMed (efetch db=pubmed): konkatenacja <AbstractText>.
  - Crossref (message.abstract): strip tagów <...> -> spacja, unescape encji; whitespace Unicode ZACHOWANY.
  - OpenAlex: rekonstrukcja abstract_inverted_index (sort po pozycjach, join pojedynczą spacją).
  - Semantic Scholar: pole abstract (plain), bez zmian.

Detekcja: obecność/brak każdego z 51 codepointów (NIE ASCII-fallback). Eligibility: niepusty po strip.
"""
import csv, re, html, os, unicodedata
from lxml import etree

MATHML_NS = "http://www.w3.org/1998/Math/MathML"
HERE = os.path.dirname(os.path.abspath(__file__))
CODEPOINTS_CSV = os.path.join(HERE, "p1_codepoints_v1.csv")

# ---------- instrument (51 codepointów) ----------
def load_codepoints(path=CODEPOINTS_CSV):
    cps = []
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cp = int(row["codepoint"].replace("U+", ""), 16)
            cps.append({"cp": cp, "char": chr(cp), "hex": row["codepoint"],
                        "class_id": int(row["class_id"]), "class_label": row["class_label"],
                        "role": row["role"]})
    assert len(cps) == len({c["cp"] for c in cps}), "duplikat codepointu"
    return cps

CODEPOINTS = load_codepoints()

# ---------- eligibility ----------
def is_eligible(text):
    """non-eligible (C-4): None / pusty / sam whitespace po strip. (404/timeout obsługiwane upstream.)"""
    return text is not None and text.strip() != ""

# ---------- JATS ----------
def _is_mathml(el):
    t = el.tag
    return isinstance(t, str) and t.startswith("{" + MATHML_NS + "}")

def _localname(el):
    t = el.tag
    if not isinstance(t, str):
        return None
    return t.split("}", 1)[1] if "}" in t else t

def _gather_text(el, out, include_tail=True):
    """Rekurencyjnie zbiera tekst, POMIJAJĄC poddrzewa MathML (ich .tail zostaje)."""
    if _is_mathml(el):
        if include_tail and el.tail:
            out.append(el.tail)
        return
    if el.text:
        out.append(el.text)
    for child in el:
        _gather_text(child, out, include_tail=True)
    if include_tail and el.tail:
        out.append(el.tail)

def _select_main_abstracts(root):
    """main abstract(y): <abstract> w <article-meta>, NIE <trans-abstract>,
    pomijamy abstract-type graphical/teaser; w kolejności dokumentu."""
    abstracts = []
    for am in root.iter("{*}article-meta"):
        for ab in am.iter("{*}abstract"):
            if _localname(ab) != "abstract":
                continue
            atype = (ab.get("abstract-type") or "").lower()
            if atype in ("graphical", "teaser", "graphical-abstract"):
                continue
            abstracts.append(ab)
        break  # tylko pierwszy article-meta
    return abstracts

def extract_jats(xml):
    """Zwraca (abstract_text, structural_subsup_count) lub (None, 0) gdy brak."""
    if isinstance(xml, str):
        xml = xml.encode("utf-8")
    parser = etree.XMLParser(recover=True, resolve_entities=True, huge_tree=True)
    root = etree.fromstring(xml, parser=parser)
    if root is None:
        return None, 0
    abstracts = _select_main_abstracts(root)
    if not abstracts:
        return None, 0
    parts = []
    subsup = 0
    for ab in abstracts:
        for el in ab.iter():
            if _is_mathml(el):
                continue
            if _localname(el) in ("sup", "sub"):
                subsup += 1
        out = []
        if ab.text:
            out.append(ab.text)
        for child in ab:
            _gather_text(child, out, include_tail=True)
        parts.append("".join(out))
    text = "\n".join(parts)
    return (text if text.strip() else None), subsup

# ---------- PubMed ----------
def extract_pubmed(xml):
    if isinstance(xml, str):
        xml = xml.encode("utf-8")
    parser = etree.XMLParser(recover=True, resolve_entities=True, huge_tree=True)
    root = etree.fromstring(xml, parser=parser)
    if root is None:
        return None
    parts = []
    for at in root.iter("{*}AbstractText"):
        out = []
        if at.text:
            out.append(at.text)
        for child in at:
            _gather_text(child, out, include_tail=True)
        parts.append("".join(out))
    text = "\n".join(parts)
    return text if text.strip() else None

# ---------- Crossref ----------
def extract_crossref(abstract_str):
    """strip tagów -> spacja, unescape encji; whitespace Unicode ZACHOWANY (NIE collapse)."""
    if abstract_str is None:
        return None
    s = re.sub(r"<[^>]+>", " ", abstract_str)   # tagi -> pojedyncza spacja ASCII
    s = html.unescape(s)
    return s if s.strip() else None

# ---------- OpenAlex ----------
def reconstruct_openalex(inverted_index):
    """sort po pozycjach, join pojedynczą spacją. Zwraca None gdy brak/empty."""
    if not inverted_index:
        return None
    pos = {}
    for word, positions in inverted_index.items():
        for p in positions:
            pos[p] = word
    if not pos:
        return None
    text = " ".join(pos[i] for i in range(max(pos) + 1) if i in pos)
    return text if text.strip() else None

# ---------- Semantic Scholar ----------
def extract_s2(abstract_str):
    if abstract_str is None:
        return None
    return abstract_str if abstract_str.strip() else None

# ---------- detekcja codepointów ----------
def count_codepoints(text, codepoints=CODEPOINTS):
    """Zwraca dict: per-codepoint present(bool)+count, per-class any_present(bool)."""
    if text is None:
        text = ""
    per_cp = {}
    per_class = {}
    for c in codepoints:
        n = text.count(c["char"])
        per_cp[c["hex"]] = {"present": n > 0, "count": n,
                            "class_id": c["class_id"], "role": c["role"]}
        cid = c["class_id"]
        per_class.setdefault(cid, {"any_present": False, "role": c["role"]})
        if n > 0:
            per_class[cid]["any_present"] = True
    return {"per_codepoint": per_cp, "per_class": per_class}

if __name__ == "__main__":
    print(f"Załadowano {len(CODEPOINTS)} codepointów; "
          f"primary={sum(1 for c in CODEPOINTS if c['role']=='primary')}, "
          f"exploratory={sum(1 for c in CODEPOINTS if c['role']=='exploratory')}")
