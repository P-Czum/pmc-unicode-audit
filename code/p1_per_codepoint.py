#!/usr/bin/env python3
"""P1 — tabela zachowania warunkowego PER CODEPOINT (backing manuskryptu Tabela 4 / §3.7).
Wejście: data/processed/p1_matrix_long.csv. Wyjście: results/tables/p1_per_codepoint.csv.
Reprodukuje liczby ad-hoc z §3.7 deterministycznie."""
import csv, os, sys
from collections import defaultdict
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M=os.path.join(ROOT,"data","processed","p1_matrix_long.csv")
META=os.path.join(ROOT,"code","p1_codepoints_v1.csv")
def tf(v): return str(v).strip().lower() in ("true","1","yes")
name={r["codepoint"]:r["unicode_name"] for r in csv.DictReader(open(META,encoding="utf-8"))}
jats=defaultdict(int); elig=defaultdict(lambda:defaultdict(int)); pres=defaultdict(lambda:defaultdict(int))
with open(M,encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        cp=r["codepoint"]; s=r["source"]
        if tf(r["jats_present"]):
            if s=="pubmed": jats[cp]+=1
            if tf(r["source_eligible"]):
                elig[cp][s]+=1
                if tf(r["source_present"]): pres[cp][s]+=1
srcs=["pubmed","crossref","openalex","s2"]
out=os.path.join(ROOT,"results","tables","p1_per_codepoint.csv")
with open(out,"w",newline="",encoding="utf-8") as fh:
    w=csv.writer(fh); w.writerow(["codepoint","unicode_name","jats_prevalence"]+[f"{s}_pct" for s in srcs])
    for cp in sorted(jats,key=lambda c:-jats[c]):
        row=[cp,name.get(cp,""),jats[cp]]
        for s in srcs:
            e=elig[cp][s]; row.append(round(100*pres[cp][s]/e,1) if e else "")
        w.writerow(row)
print("zapisano",out)
