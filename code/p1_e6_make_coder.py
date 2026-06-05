#!/usr/bin/env python3
"""Generuje jednoplikowy ślepy koder HTML z arkusza p1_e6_worksheet.csv."""
import csv, json, os, html as _h
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows=list(csv.DictReader(open(os.path.join(ROOT,"data","processed","p1_e6_worksheet.csv"),encoding="utf-8")))
recs=[{"id":r["audit_id"],"sc":r["source_code"],"cls":r["class_id"],
       "cps":r["codepoints_in_jats"],"cpname":r.get("cp_name",""),"jats":r["jats_snippet"],
       "api":r["api_abstract_excerpt"],"apidesc":r.get("api_cp_desc",""),"summ":r.get("summary",""),"in_api":r["codepoint_present_in_api"]} for r in rows]
DATA=json.dumps(recs,ensure_ascii=False)
HTML=r'''<!DOCTYPE html><html lang="pl"><head><meta charset="utf-8">
<title>E6 — ślepy koder mechanizmu</title>
<style>
:root{font-family:system-ui,Segoe UI,Arial,sans-serif}
body{max-width:860px;margin:24px auto;padding:0 16px;color:#1a1a1a}
.bar{height:8px;background:#eee;border-radius:4px;overflow:hidden;margin:8px 0 16px}
.bar>div{height:100%;background:#2563eb;width:0%}
.card{border:1px solid #ddd;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.06)}
.meta{color:#666;font-size:13px;margin-bottom:8px}
.lbl{display:inline-block;background:#f1f5f9;border-radius:6px;padding:2px 8px;margin-right:6px;font-size:12px}
.snip{font-family:ui-monospace,Consolas,monospace;font-size:14px;background:#fafafa;border:1px solid #eee;border-radius:8px;padding:10px 12px;margin:6px 0;white-space:pre-wrap;word-break:break-word;line-height:1.5}
.snip mark{background:#fde68a;font-weight:700;padding:0 2px;border-radius:3px}
h4{margin:14px 0 4px;font-size:13px;color:#444;text-transform:uppercase;letter-spacing:.04em}
.btns{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px}
button.cat{text-align:left;padding:10px 12px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;cursor:pointer;font-size:14px}
button.cat:hover{background:#eff6ff;border-color:#2563eb}
button.cat b{display:inline-block;width:20px;color:#2563eb}
.nav{margin-top:14px;display:flex;gap:8px;align-items:center}
.nav button{padding:6px 12px;border:1px solid #ccc;border-radius:6px;background:#fff;cursor:pointer}
#done{display:none}
textarea{width:100%;height:160px;font-family:monospace;font-size:12px}
.pill{font-size:12px;color:#059669}
.warn{color:#b45309;font-size:13px}
</style></head><body>
<h2>E6 — ślepy audyt mechanizmu</h2>
<p class="warn">Zasada ślepości: NIE wiesz, które źródło to A, a które B — to celowe. Oceniaj wyłącznie z dowodu poniżej. Po skończeniu zrób przerwę i zakoduj DRUGI raz (pass „t2”) dla Cohen's kappa.</p>
<p style="font-size:13px;background:#f8fafc;border:1px solid #e2e8f0;padding:8px 10px;border-radius:8px"><!--LEGENDA-WS--><b>Jak czytać:</b> podświetlony <mark>«znak»</mark> to znak z JATS (jego nazwa wyżej). Porównaj, co jest w tym samym miejscu w API. Specjalne spacje są oznaczone ramką: <b>⟦NBSP⟧ ⟦THIN-SP⟧ ⟦HAIR-SP⟧ ⟦NNBSP⟧</b> (nie-ASCII). Zwykła spacja BEZ ramki = ASCII (U+0020). Widoczne „-", „'", "\"" w API = ASCII. <b>Klasa 5 (spacje): człowiek nie odróżni rodzaju spacji — gdy pasek mówi „SERIALIZACJA", klikaj 3.</b></p>
<label>Przebieg: <select id="pass"><option value="t1">t1 (pierwszy)</option><option value="t2">t2 (blind-duplicate)</option></select></label>
&nbsp;<span class="pill" id="cnt"></span>
<div class="bar"><div id="prog"></div></div>
<div id="view"></div>
<div id="done">
  <h3>Skończone ✓</h3><p>Skopiuj poniższy CSV do pliku lub kliknij „Pobierz”.</p>
  <button class="nav" onclick="dl()">Pobierz CSV</button>
  <textarea id="out" readonly></textarea>
</div>
<script>
const DATA=__DATA__;
const CATS=[["substitution","substytucja (znak → ASCII, np. − → -)"],
["deletion","usunięcie (znak zniknął, nic w to miejsce)"],
["serialization-loss","utrata przez format/tokenizację (np. spacja scalona)"],
["field-specific-normalization","jest gdzie indziej, ale nie w abstrakcie"],
["html-xml-stripping","utrata przy zdejmowaniu tagów"],
["upstream-absent-in-api-source","API w ogóle nie ma tego fragmentu"],
["ambiguous","niejednoznaczne"]];
// kolejność losowa per załadowanie (anty-pamięć dla t2)
let order=[...DATA.keys()]; for(let i=order.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[order[i],order[j]]=[order[j],order[i]];}
let pos=0; const ans={};
const view=document.getElementById('view'), prog=document.getElementById('prog'), cnt=document.getElementById('cnt');
function hl(s){return _esc(s).replace(/«(.*?)»/g,'<mark>$1</mark>');}
function _esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
function render(){
  if(pos>=order.length){finish();return;}
  const r=DATA[order[pos]];
  const clsName=r.cls==='1'?'klasa 1 — typograficzna':'klasa 5 — whitespace';
  view.innerHTML=`<div class="card">
    <div class="meta"><span class="lbl">źródło ${r.sc}</span><span class="lbl">${clsName}</span><span class="lbl">${_esc(r.cps)}</span>
    <span class="lbl">znak w API: ${r.in_api==='1'?'TAK':'NIE'}</span> <span style="float:right">${pos+1}/${order.length}</span></div>
    <div class="meta">Podświetlony znak: <b>${_esc(r.cpname)}</b></div>
    <h4>JATS (źródłowy abstrakt)</h4><div class="snip">${hl(r.jats)||'[brak]'}</div>
    <h4>API (zwrócony abstrakt)</h4><div class="snip">${hl(r.api)}</div>
    <div class="meta">W API w tym miejscu: <b>${_esc(r.apidesc)}</b></div>
    <div class="summ" style="margin-top:14px;padding:12px 14px;background:#0f172a;color:#e2e8f0;border-radius:8px;font-size:18px;font-family:ui-monospace,Consolas,monospace;text-align:center">${_esc(r.summ)||'—'}</div>
    <div class="btns">${CATS.map((c,i)=>`<button class="cat" onclick="pick('${c[0]}')"><b>${i+1}</b>${c[1]}</button>`).join('')}</div>
    <div class="nav"><button onclick="back()">← cofnij</button><span>${Object.keys(ans).length} zakodowanych</span></div>
  </div>`;
  prog.style.width=(100*pos/order.length)+'%';
  cnt.textContent=`zakodowano ${Object.keys(ans).length}/${order.length}`;
}
function pick(cat){ans[DATA[order[pos]].id]=cat;pos++;render();}
function back(){if(pos>0)pos--;render();}
document.addEventListener('keydown',e=>{const n=parseInt(e.key);if(n>=1&&n<=CATS.length){pick(CATS[n-1][0]);}});
function finish(){
  document.getElementById('view').style.display='none';
  document.querySelector('.bar').style.display='none';
  const pass=document.getElementById('pass').value;
  let csv='audit_id,'+(pass==='t2'?'mechanism_human_t2':'mechanism_human_t1')+'\n';
  DATA.forEach(r=>{csv+=r.id+','+(ans[r.id]||'')+'\n';});
  document.getElementById('out').value=csv;
  document.getElementById('done').style.display='block';
  window._csv=csv;
}
function dl(){const pass=document.getElementById('pass').value;
  const b=new Blob([window._csv],{type:'text/csv'});const a=document.createElement('a');
  a.href=URL.createObjectURL(b);a.download='p1_e6_coding_'+pass+'.csv';a.click();}
render();
</script></body></html>'''
out=os.path.join(ROOT,"data","processed","p1_e6_coder.html")
open(out,"w",encoding="utf-8").write(HTML.replace("__DATA__",DATA))
b=open(out,"rb").read()
print("written",out,"bytes:",len(b),"nulls:",b.count(b'\x00'),"records:",len(recs))
