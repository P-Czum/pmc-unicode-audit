#!/usr/bin/env python3
"""
E6 — po wypełnieniu arkusza: Cohen's kappa (intra-rater blind-duplicate) + % potwierdzenia mechanizmu.
Wejście: data/processed/p1_e6_worksheet.csv z wypełnionymi mechanism_human_t1 ORAZ mechanism_human_t2.
         data/processed/p1_e6_key.json (A/B→źródło).  (opcjonalnie p1_e6_programmatic.csv do cross-checku)
Reguła §E6: etykieta 'systematic loss' utrzymana, jeśli deterministyczny mechanizm potwierdzony w ≥90% audytowanych (ambiguous→mianownik).
"""
import csv, json, os, collections, math, sys
try:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows cp1250 print fix
except Exception:
    pass
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
P=os.path.join(ROOT,"data","processed")
DETERMINISTIC={"substitution","deletion","html-xml-stripping","serialization-loss",
               "field-specific-normalization","upstream-absent-in-api-source"}

def cohen_kappa(a,b):
    cats=sorted(set(a)|set(b)); n=len(a)
    if n==0: return float("nan")
    po=sum(1 for x,y in zip(a,b) if x==y)/n
    ca=collections.Counter(a); cb=collections.Counter(b)
    pe=sum((ca[c]/n)*(cb[c]/n) for c in cats)
    return (po-pe)/(1-pe) if pe!=1 else 1.0, po

def main():
    ws=list(csv.DictReader(open(os.path.join(P,"p1_e6_worksheet.csv"),encoding="utf-8")))
    key=json.load(open(os.path.join(P,"p1_e6_key.json"),encoding="utf-8"))["mapping"]
    # jeśli arkusz pusty, spróbuj scalić eksporty z kodera HTML
    def load_coding(fn,col):
        fp=os.path.join(P,fn)
        if not os.path.exists(fp): return {}
        return {r["audit_id"]:r.get(col,"").strip().lower() for r in csv.DictReader(open(fp,encoding="utf-8"))}
    c1=load_coding("p1_e6_coding_t1.csv","mechanism_human_t1")
    c2=load_coding("p1_e6_coding_t2.csv","mechanism_human_t2")
    t1=[(r["mechanism_human_t1"].strip().lower() or c1.get(r["audit_id"],"")) for r in ws]
    t2=[(r["mechanism_human_t2"].strip().lower() or c2.get(r["audit_id"],"")) for r in ws]
    if any(x=="" for x in t1) or any(x=="" for x in t2):
        n1=sum(x!="" for x in t1); n2=sum(x!="" for x in t2)
        print(f"NIEKOMPLETNE: t1 wypełnione {n1}/100, t2 {n2}/100. Uzupełnij OBA przebiegi (blind-duplicate) i uruchom ponownie.")
        return
    kap,po=cohen_kappa(t1,t2)
    print(f"Cohen's kappa (intra-rater, t1 vs t2) = {kap:.3f} | observed agreement = {po*100:.1f}%")
    # potwierdzenie per komórka (źródło×klasa), używając t1 jako primary
    by=collections.defaultdict(list)
    for r,m in zip(ws,t1):
        src=key[r["source_code"]]; by[(src,r["class_id"])].append(m)
    print("\nPotwierdzenie mechanizmu per komórka (ambiguous w mianowniku):")
    for cell,labs in sorted(by.items()):
        det=sum(1 for m in labs if m in DETERMINISTIC); n=len(labs)
        rate=100*det/n
        verdict="UTRZYMANE (loss)" if rate>=90 else "RELABEL → 'loss, mechanizm niepotwierdzony'"
        dom=collections.Counter(labs).most_common(1)[0]
        print(f"  {cell}: {det}/{n} = {rate:.1f}% deterministyczny → {verdict} | dominujący: {dom[0]} ({dom[1]})")
    # cross-check z programmatic (opcjonalnie)
    pp=os.path.join(P,"p1_e6_programmatic.csv")
    if os.path.exists(pp):
        g={r["audit_id"]:r["programmatic_guess"] for r in csv.DictReader(open(pp,encoding="utf-8"))}
        agree=sum(1 for r,m in zip(ws,t1) if g.get(r["audit_id"],"")==m)
        print(f"\nCross-check human(t1) vs programmatic: zgodność {agree}/{len(ws)} = {100*agree/len(ws):.1f}%")

if __name__=="__main__": main()
