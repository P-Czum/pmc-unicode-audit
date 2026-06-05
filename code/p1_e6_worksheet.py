#!/usr/bin/env python3
"""E6 — ślepy arkusz + klucz + programatyczny first-pass. Specjalne spacje widoczne, znak z JATS i odpowiednik w API nazwane."""
import csv, json, os, re as _re, unicodedata as _ud, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p1_extract_v1 as X

HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
RUN=os.path.join(ROOT,"data","raw","p1_run")
EXPORT=os.path.join(ROOT,"results","tables","p1_mechanism_audit_export.csv")
KEY={"A":"pubmed","B":"openalex"}
ASCII_FB={0x2010:"-",0x2011:"-",0x2013:"-",0x2014:"-",0x2212:"-",0x2018:"'",0x2019:"'",0x201C:'"',0x201D:'"'}
WS_LABEL={" ":"⟦NBSP⟧"," ":"⟦THIN-SP⟧"," ":"⟦HAIR-SP⟧"," ":"⟦NNBSP⟧"}
WSset=set(WS_LABEL)
CP=list(X.CODEPOINTS)
def class_cps(cid): return [c for c in CP if c["class_id"]==cid]
def cpname(ch):
    try: return _ud.name(ch)
    except ValueError: return "(no name)"
def visible_ws(t): return "".join(WS_LABEL.get(c,c) for c in t) if t else t
def disp_target(ch): return WS_LABEL.get(ch, ch)
def _names(region):
    return ", ".join(f"{cpname(c)} (U+{ord(c):04X}{', ASCII' if ord(c)<128 else ', nie-ASCII'})" for c in region)

def jats_text(pmcid):
    p=os.path.join(RUN,pmcid,"jats.xml")
    if not os.path.exists(p): return None
    t,_=X.extract_jats(open(p,"rb").read()); return t
def api_text(pmcid, source):
    d=os.path.join(RUN,pmcid)
    if source=="pubmed":
        p=os.path.join(d,"pubmed.xml"); return X.extract_pubmed(open(p,"rb").read()) if os.path.exists(p) else None
    if source=="openalex":
        p=os.path.join(d,"openalex.json")
        if not os.path.exists(p): return None
        j=json.load(open(p,encoding="utf-8")); return X.reconstruct_openalex(j.get("abstract_inverted_index"))
    return None

def snippet(text, ch, win=45):
    i=text.find(ch)
    if i<0: return ""
    a=max(0,i-win); b=min(len(text),i+win+1)
    return ("…" if a>0 else "")+visible_ws(text[a:i])+"«"+disp_target(ch)+"»"+visible_ws(text[i+1:b])+("…" if b<len(text) else "")

def api_aligned(at, jt, ch, win=70):
    """Okno API w MIEJSCU znaku: pozycja gdzie słowo PRZED i PO znaku stoją blisko. Gdy brak fragmentu → komunikat."""
    if not at: return "[API: brak/empty]"
    i=jt.find(ch)
    if i<0: return visible_ws(at[:300])+("…" if len(at)>300 else "")
    L=_re.findall(r"[A-Za-z0-9]{3,}", jt[max(0,i-45):i]); R=_re.findall(r"[A-Za-z0-9]{3,}", jt[i+1:i+46])
    for lw in reversed(L[-3:] if L else []):
        for rw in (R[:3] if R else []):
            k=at.find(lw)
            while k>=0:
                m=at.find(rw, k+len(lw))
                if 0<=(m-(k+len(lw)))<=35:
                    a=max(0,k-15); b=min(len(at), m+len(rw)+15)
                    return ("…" if a>0 else "")+visible_ws(at[a:b])+("…" if b<len(at) else "")
                k=at.find(lw, k+1)
    if not any(w in at for w in (L[-2:]+R[:2])):
        return "[‼ ten fragment NIE występuje w abstrakcie API — możliwe inne/krótsze API]"
    for w in (L[-1:]+R[:1]):
        k=at.find(w)
        if k>=0:
            a=max(0,k-60); b=min(len(at),k+len(w)+60)
            return "[≈ przybliżone okno] "+("…" if a>0 else "")+visible_ws(at[a:b])+("…" if b<len(at) else "")
    return visible_ws(at[:300])+("…" if len(at)>300 else "")

def api_counterpart_marked(jt, at, ch):
    if not at: return ("[API: brak/empty]","[API pusty]")
    i=jt.find(ch)
    if i<0: return (api_aligned(at,jt,ch),"?")
    left=jt[max(0,i-14):i]; right=jt[i+1:i+15]
    start=-1; k=-1
    for L in range(len(left),2,-1):
        kk=at.find(left[-L:])
        if kk>=0: k=kk; start=kk+L; break
    if start<0: return (api_aligned(at,jt,ch),"≈ porównaj wzrokowo")
    j=-1; rlen=0
    for L in range(len(right),2,-1):
        jj=at.find(right[:L], start)
        if jj>=0 and jj-start<=10: j=jj; rlen=L; break
    if j<0: return (api_aligned(at,jt,ch),"≈ porównaj wzrokowo")
    region=at[start:j]
    if len(region)>4 or not all((ord(c)<128) or (c in WSset) or (c==ch) for c in region):
        return (api_aligned(at,jt,ch),"≈ porównaj wzrokowo")
    a=max(0,k-40); b=min(len(at), j+rlen+40)
    body=("…" if a>0 else "")+visible_ws(at[a:start])+"«"+(visible_ws(region) if region else "∅")+"»"+visible_ws(at[j:b])+("…" if b<len(at) else "")
    if ch in region: desc=f"ZACHOWANY — ten sam znak ({cpname(ch)})"
    elif region=="": desc="USUNIĘTY — sąsiednie znaki zlepione (∅)"
    else: desc="w API: "+_names(region)
    return (body,desc)

def make_summary(ch, desc):
    Lp=f"{disp_target(ch)}  {cpname(ch)}"
    if desc.startswith("w API: "): Rp=desc[len("w API: "):]
    elif desc.startswith("USUNIĘTY"): Rp="∅  usunięty / słowa zlepione"
    elif desc.startswith("ZACHOWANY"): Rp="ten sam znak (zachowany)"
    else: Rp="?  — porównaj wzrokowo z API"
    return f"{Lp}   →   {Rp}"

def pubmed_other_has(pmcid, ch):
    p=os.path.join(RUN,pmcid,"pubmed.xml")
    if not os.path.exists(p): return False
    raw=open(p,encoding="utf-8",errors="replace").read(); at=api_text(pmcid,"pubmed") or ""
    return (ch in raw) and (ch not in at)
def oa_rawtokens_has(pmcid, ch):
    p=os.path.join(RUN,pmcid,"openalex.json")
    if not os.path.exists(p): return False
    j=json.load(open(p,encoding="utf-8")); inv=j.get("abstract_inverted_index") or {}
    return any(ch in tok for tok in inv.keys())

ws=[]; prog=[]
for r in csv.DictReader(open(EXPORT,encoding="utf-8")):
    aid=r["audit_id"]; pmcid=r["pmcid"]; cid=int(r["class_id"]); sc=r["source_code"]; src=KEY[sc]
    jt=jats_text(pmcid) or ""; at=api_text(pmcid,src) or ""
    present=[c for c in class_cps(cid) if c["char"] in jt]; cp0=present[0] if present else None
    cp_in_api=bool(cp0) and (cp0["char"] in at)
    body,desc=(api_counterpart_marked(jt,at,cp0["char"]) if cp0 else ((visible_ws(at[:300]) if at else "[API: brak/empty]"),""))
    if cp0 and cid==5:
        # człowiek nie odróżnia rodzaju spacji wzrokowo → mechanizm rozstrzyga komputer/struktura
        desc=("specjalna spacja NIEOBECNA w API (znormalizowana do zwykłej spacji lub zlepiona) → serializacja/format" if not cp_in_api
              else "specjalna spacja ZACHOWANA w API")
        summary=(f"{disp_target(cp0['char'])}  {cpname(cp0['char'])}   →   znika jako odrębny znak → SERIALIZACJA (klasa 5)"
                 if not cp_in_api else f"{disp_target(cp0['char'])}   →   ZACHOWANY")
    guess="ambiguous"
    if cp0 and not cp_in_api:
        if src=="pubmed":
            fb=ASCII_FB.get(cp0["cp"])
            if pubmed_other_has(pmcid, cp0["char"]): guess="field-specific-normalization"
            elif fb and fb in at: guess="substitution"
            else: guess="deletion"
        elif src=="openalex" and cid==5:
            guess="serialization-loss" if not oa_rawtokens_has(pmcid, cp0["char"]) else "reconstruction-loss"
    ws.append({"audit_id":aid,"source_code":sc,"class_id":cid,
        "codepoints_in_jats":";".join(c["hex"] for c in present),
        "cp_name":(cpname(cp0["char"])+" ("+cp0["hex"]+", nie-ASCII)") if cp0 else "",
        "summary":(summary if (cp0 and cid==5) else (make_summary(cp0["char"],desc) if cp0 else "")),
        "jats_snippet":snippet(jt,cp0["char"]) if cp0 else "",
        "api_abstract_excerpt":body,"api_cp_desc":desc,
        "codepoint_present_in_api":int(cp_in_api),"mechanism_human_t1":"","mechanism_human_t2":""})
    prog.append({"audit_id":aid,"programmatic_guess":guess})

os.makedirs(os.path.join(ROOT,"data","processed"),exist_ok=True)
def wr(path,rows,cols):
    with open(path,"w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
wr(os.path.join(ROOT,"data","processed","p1_e6_worksheet.csv"),ws,
   ["audit_id","source_code","class_id","codepoints_in_jats","cp_name","summary","jats_snippet","api_abstract_excerpt","api_cp_desc","codepoint_present_in_api","mechanism_human_t1","mechanism_human_t2"])
wr(os.path.join(ROOT,"data","processed","p1_e6_programmatic.csv"),prog,["audit_id","programmatic_guess"])
json.dump({"mapping":KEY,"note":"SEAL: otworzyć po kodowaniu"},open(os.path.join(ROOT,"data","processed","p1_e6_key.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("rows:",len(ws),"| guess:",dict(collections.Counter(p["programmatic_guess"] for p in prog)))
