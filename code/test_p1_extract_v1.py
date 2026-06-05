#!/usr/bin/env python3
"""Test 'jak skała' dla p1_extract_v1: determinizm + poprawność per klasa + API + integracja pilot."""
import os, json
import p1_extract_v1 as X

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(HERE, "..", "data", "raw", "figure1_examples")
passed = 0; failed = 0
def check(cond, name):
    global passed, failed
    if cond: passed += 1
    else: failed += 1; print(f"  FAIL: {name}")

NBSP = " "
SYN_JATS = (
 '<article><front><article-meta>'
 '<abstract xmlns:mml="http://www.w3.org/1998/Math/MathML">'
 '<title>Abstract</title>'
 '<sec><title>Background</title>'
 '<p>We found β = −0.21 — significant, Covid‐19 with ‘quotes’ and'
 ' NBSP' + NBSP + 'here and H<sub>2</sub>O and '
 '<mml:math><mml:mi>SHOULDBEEXCLUDED</mml:mi></mml:math> tail.</p></sec>'
 '</abstract>'
 '<trans-abstract><p>FRENCHTRANS γ</p></trans-abstract>'
 '</article-meta></front></article>'
)

# --- JATS extraction ---
txt, subsup = X.extract_jats(SYN_JATS)
check(txt is not None, "jats: nonempty")
check("Background" in txt, "jats: title/label INCLUDED (C-3)")
check("Abstract" in txt, "jats: top title included")
check("FRENCHTRANS" not in txt, "jats: trans-abstract EXCLUDED")
check("SHOULDBEEXCLUDED" not in txt, "jats: MathML text EXCLUDED")
check("H2O" in txt.replace(" ",""), "jats: <sub>2</sub> text 2 included")
check(subsup == 1, f"jats: structural sub/sup count==1 (got {subsup})")

# --- codepoint detection on JATS ---
cc = X.count_codepoints(txt)
for hexcp, label in [("U+03B2","beta"),("U+2212","minus"),("U+2014","em-dash"),
                     ("U+2010","uni-hyphen"),("U+2018","lquote"),("U+2019","rquote"),
                     ("U+00A0","NBSP")]:
    check(cc["per_codepoint"][hexcp]["present"], f"jats codepoint present: {hexcp} {label}")
# class-level
check(cc["per_class"][1]["any_present"], "class1 typo present")
check(cc["per_class"][3]["any_present"], "class3 greek present")
check(cc["per_class"][5]["any_present"], "class5 whitespace present")

# --- determinism ---
t2,s2 = X.extract_jats(SYN_JATS)
check(txt == t2 and subsup == s2, "determinism: jats identical across runs")
check(X.count_codepoints(txt) == X.count_codepoints(t2), "determinism: codepoint counts identical")

# --- eligibility ---
check(X.is_eligible("x") and not X.is_eligible("") and not X.is_eligible("   ")
      and not X.is_eligible(NBSP) and not X.is_eligible(None), "eligibility rules (C-4)")

# --- Crossref: strip tags, preserve NBSP ---
cr = '<jats:p>Hello β world' + NBSP + 'x</jats:p>'
crt = X.extract_crossref(cr)
check(crt is not None and "<jats:p>" not in crt and "β" in crt and NBSP in crt,
      "crossref: tags stripped, beta+NBSP preserved")
check(X.extract_crossref(None) is None, "crossref: None -> None")

# --- OpenAlex reconstruction ---
inv = {"Hello":[0], "world":[1], "Hello-again":[2]}
oa = X.reconstruct_openalex(inv)
check(oa == "Hello world Hello-again", f"openalex: reconstruct order (got {oa!r})")
check(X.reconstruct_openalex({}) is None and X.reconstruct_openalex(None) is None, "openalex: empty -> None")

# --- Semantic Scholar passthrough ---
check(X.extract_s2("abc") == "abc" and X.extract_s2("") is None and X.extract_s2(None) is None, "s2 passthrough")

# --- PubMed ---
pm = '<PubmedArticle><Abstract><AbstractText>First β.</AbstractText>'\
     '<AbstractText Label="METHODS">Second — dash.</AbstractText></Abstract></PubmedArticle>'
pmt = X.extract_pubmed(pm)
check(pmt is not None and "First" in pmt and "Second" in pmt and "—" in pmt, "pubmed: AbstractText join")

# --- INTEGRACJA: plik pilotowy 12997142 ---
jp = os.path.join(PILOT, "12997142_jats.xml")
if os.path.exists(jp):
    raw = open(jp, "rb").read()
    ptxt, psub = X.extract_jats(raw)
    check(ptxt is not None and "death anxiety" in ptxt, "pilot JATS: body extracted")
    check("Background" in ptxt, "pilot JATS: section title included (C-3)")
    pcc = X.count_codepoints(ptxt)
    # JATS pilotu zawiera: U+2010 (Covid‐19), U+03B2 (β), U+2212 (−), smart quotes
    for hexcp in ["U+2010","U+03B2","U+2212","U+2018","U+2019"]:
        check(pcc["per_codepoint"][hexcp]["present"], f"pilot JATS codepoint: {hexcp}")
    # determinizm na realnym pliku
    ptxt2,_ = X.extract_jats(raw)
    check(ptxt == ptxt2, "pilot JATS: determinism")
    # OpenAlex pilot
    oaj = json.load(open(os.path.join(PILOT,"12997142_openalex.json"), encoding="utf-8"))
    oatxt = X.reconstruct_openalex(oaj.get("abstract_inverted_index"))
    check(oatxt is not None and "death" in oatxt.lower(), "pilot OpenAlex: reconstructed")
    # Crossref pilot
    crj = json.load(open(os.path.join(PILOT,"12997142_crossref.json"), encoding="utf-8"))
    crtxt = X.extract_crossref(crj.get("message", crj).get("abstract"))
    check(crtxt is not None and "<jats:" not in crtxt and "death" in crtxt.lower(), "pilot Crossref: stripped")
else:
    print("  (pominięto integrację — brak pliku pilotowego)")

print(f"\n=== TESTY: {passed} passed, {failed} failed ===")
exit(1 if failed else 0)
