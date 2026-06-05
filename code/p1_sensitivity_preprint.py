#!/usr/bin/env python3
"""Sensitivity: primary conditional preservation z i bez rekordów preprintowych (DOI 10.1101 / openRxiv). Wektorowo."""
import pandas as pd, math, csv
cols=["pmcid","doi","publisher","source","class_id","jats_present","source_present","source_eligible"]
df=pd.read_csv("data/processed/p1_matrix_long.csv", usecols=cols, dtype=str).fillna("")
for c in ("jats_present","source_present","source_eligible"): df[c]=(df[c]=="1")
df["class_id"]=df["class_id"].astype(int)

pp=df.drop_duplicates("pmcid")[["pmcid","doi","publisher"]]
preprint = pp["doi"].str.startswith("10.1101") | pp["publisher"].str.contains("Rxiv|Cold Spring",case=False,regex=True)
pre=set(pp.loc[preprint,"pmcid"]); Ntot=pp["pmcid"].nunique()
print(f"N={Ntot} | preprint={len(pre)} ({100*len(pre)/Ntot:.2f}%)")

Z=1.959964
def wilson(k,n):
    if n==0: return (float('nan'),)*3
    p=k/n; den=1+Z*Z/n; c=(p+Z*Z/(2*n))/den
    h=Z*math.sqrt(p*(1-p)/n+Z*Z/(4*n*n))/den
    return p,max(0,c-h),min(1,c+h)
def lab(lo,hi): return "loss" if hi<0.05 else ("faithful" if lo>0.90 else "partial")

def cells(d):
    res={}
    for src in ["pubmed","crossref","openalex","s2"]:
        s=d[d.source==src]
        elig=s.groupby("pmcid")["source_eligible"].max()
        for cls in [1,2,3,5]:
            c=s[s.class_id==cls]
            g=c.groupby("pmcid").agg(jp=("jats_present","max"),sp=("source_present","max"))
            g=g.join(elig.rename("el"))
            m=g[g.jp & g.el]; res[(src,cls)]=(int(m.sp.sum()),len(m))
    return res

full=cells(df); nop=cells(df[~df.pmcid.isin(pre)])
rows=[]
for src in ["pubmed","crossref","openalex","s2"]:
    for cls in [1,2,3,5]:
        kA,nA=full[(src,cls)]; pA,loA,hiA=wilson(kA,nA)
        kB,nB=nop[(src,cls)];  pB,loB,hiB=wilson(kB,nB)
        rows.append(dict(source=src,class_id=cls,
          full=f"{kA}/{nA}={100*pA:.1f}% [{100*loA:.1f},{100*hiA:.1f}] {lab(loA,hiA)}",
          no_preprint=f"{kB}/{nB}={100*pB:.1f}% [{100*loB:.1f},{100*hiB:.1f}] {lab(loB,hiB)}",
          changed=("YES" if lab(loA,hiA)!=lab(loB,hiB) else "")))
with open("results/tables/p1_sensitivity_no_preprint.csv","w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=["source","class_id","full","no_preprint","changed"]); w.writeheader(); w.writerows(rows)
for r in rows:
    print(f"{r['source']:9} cl{r['class_id']}: full {r['full']:34}| bez-prep {r['no_preprint']:34}{'  <<<ZMIANA' if r['changed'] else ''}")
print("zapisano results/tables/p1_sensitivity_no_preprint.csv")
