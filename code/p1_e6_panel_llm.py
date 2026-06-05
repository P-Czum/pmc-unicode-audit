#!/usr/bin/env python3
"""E6 — EKSPLORACYJNY panel cross-model (§E8 INTER-rater). NIE zastępuje zarejestrowanego
audytu intra-rater (Haiku ×2), który pozostaje primary RQ3 (prereg deklaruje intra-, nie inter-).

Cel: sprawdzić, czy klasyfikacja mechanizmu jest ROBUSTNA między niezależnymi raterami/vendorami,
a nie tylko reprodukowalna przez jeden deterministyczny model (κ=1.0 intra-rater = sam determinizm).

Każdy model panelu klasyfikuje te same 100 ślepych rekordów (source_code A/B), temp=0, ten sam
SYSTEM_PROMPT i build_user co `p1_e6_audit_llm.py`. Raportuje:
  - Fleiss' κ inter-rater po panelu,
  - % deterministyczny per (komórka × model) + werdykt ≥90%,
  - głos większości panelu per rekord → % deterministyczny per komórka,
  - zgodność każdego modelu z zarejestrowanym Haiku (coding_t1).

Wyjście: data/processed/p1_e6_panel_coding.csv (long: audit_id, model, mechanism),
         results/p1_e6_panel_verdict.json.

Uruchomienie:  python code/p1_e6_panel_llm.py [--limit K] [--models a,b,c]
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import date
from pathlib import Path

import requests

import p1_common as C
import p1_e6_audit_llm as A6  # reużycie: CATEGORIES, parse_category, SYSTEM_PROMPT, build_user

API_BASE = "https://openrouter.ai/api/v1"
TEMPERATURE = 0.0
MAX_TOKENS = 64

# Panel cross-vendor (świadomie BEZ Anthropic — zarejestrowany audyt był Anthropic Haiku;
# czysty inter-rater cross-vendor). Edytowalne flagą --models.
PANEL = [
    "openai/gpt-4o",
    "google/gemini-2.0-flash-001",   # non-reasoning, niezawodny do 1-słowowej klasyfikacji
    "meta-llama/llama-3.1-70b-instruct",
    "mistralai/mistral-large",
    "deepseek/deepseek-chat",
]

DET = {"substitution", "deletion", "html-xml-stripping", "serialization-loss",
       "field-specific-normalization", "upstream-absent-in-api-source"}
WORKSHEET = C.PROCESSED / "p1_e6_worksheet.csv"
RESULTS = C.ROOT / "results"


def call_openrouter(key: str, model: str, system: str, user: str) -> str | None:
    """Jedno wywołanie chat/completions. Retry 3× na 5xx/timeout; 4xx -> None (np. 404 model)."""
    headers = {"Authorization": f"Bearer {key}",
               "HTTP-Referer": "https://github.com/local/p1-normalizacja",
               "X-Title": "P1 E6 cross-model audit"}
    body = {"model": model, "temperature": TEMPERATURE, "max_tokens": MAX_TOKENS,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": user}]}
    for attempt in range(4):
        try:
            r = requests.post(f"{API_BASE}/chat/completions", headers=headers,
                              json=body, timeout=120)
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"]
            if 400 <= r.status_code < 500:
                return None
        except (requests.RequestException, KeyError, IndexError):
            pass
        if attempt < 3:
            time.sleep(2 ** attempt)
    return None


def classify(key: str, model: str, row: dict) -> str:
    """Free-text + walidacja + 1 retry -> inaczej 'ambiguous' (spójnie z audytem zarejestrowanym)."""
    for _ in range(2):
        text = call_openrouter(key, model, A6.SYSTEM_PROMPT, A6.build_user(row))
        if text is None:
            return "__NA__"  # model niedostępny / błąd -> nie liczony jako rater
        cat = A6.parse_category(text)
        if cat is not None:
            return cat
    return "ambiguous"


def fleiss_kappa(items: list[dict]) -> float:
    """items: lista Counter (kategoria->liczba raterów). Zakłada stałe k raterów na rekord."""
    cats = A6.CATEGORIES
    mat = [[it.get(c, 0) for c in cats] for it in items]
    k = sum(mat[0])
    N = len(mat)
    if k < 2 or N == 0:
        return float("nan")
    P = [(sum(x * x for x in row) - k) / (k * (k - 1)) for row in mat]
    Pbar = sum(P) / N
    pj = [sum(mat[i][j] for i in range(N)) / (N * k) for j in range(len(cats))]
    Pe = sum(p * p for p in pj)
    return (Pbar - Pe) / (1 - Pe) if Pe != 1 else 1.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="DRY-RUN: K rekordów.")
    ap.add_argument("--models", default=None, help="CSV override panelu.")
    args = ap.parse_args()

    panel = args.models.split(",") if args.models else PANEL
    key = C.load_env().get("OPENROUTER_API_KEY", "")
    if not key:
        raise SystemExit("Brak OPENROUTER_API_KEY w .env")

    rows = list(csv.DictReader(open(WORKSHEET, encoding="utf-8")))
    if args.limit:
        rows = rows[:args.limit]
    assert all(r["source_code"] in ("A", "B") for r in rows), "source_code A/B"
    C.log(f"Panel cross-model (§E8 inter-rater): {len(panel)} modeli × {len(rows)} rekordów, temp=0"
          + ("  [DRY-RUN]" if args.limit else ""))

    # zarejestrowany audyt (Haiku t1) do porównania
    haiku = {}
    ct1 = C.PROCESSED / "p1_e6_coding_t1.csv"
    if ct1.exists():
        haiku = {r["audit_id"]: r["mechanism_human_t1"]
                 for r in csv.DictReader(open(ct1, encoding="utf-8"))}

    coding = []          # long form
    per_model = {}       # model -> {audit_id: mech}
    dropped = []
    for model in panel:
        C.log(f"  model {model}...")
        labels = {}
        for i, row in enumerate(rows, 1):
            m = classify(key, model, row)
            labels[row["audit_id"]] = m
            coding.append({"audit_id": row["audit_id"], "model": model, "mechanism": m})
            if i % 25 == 0:
                C.log(f"    {i}/{len(rows)}")
        na = sum(1 for v in labels.values() if v == "__NA__")
        if na > len(rows) * 0.5:
            dropped.append(model)
            C.log(f"    DROP {model}: {na}/{len(rows)} __NA__")
        else:
            per_model[model] = labels

    suffix = "_DRYRUN" if args.limit else ""
    _write(C.PROCESSED / f"p1_e6_panel_coding{suffix}.csv", coding,
           ["audit_id", "model", "mechanism"])

    raters = list(per_model)
    key_map = {}
    kp = C.PROCESSED / "p1_e6_key.json"
    if kp.exists():
        key_map = json.load(open(kp, encoding="utf-8"))["mapping"]

    # Fleiss κ po panelu (na rekordach z pełnym kompletem raterów, __NA__ -> ambiguous w mianowniku)
    import collections
    items = []
    for row in rows:
        c = collections.Counter()
        for model in raters:
            lab = per_model[model][row["audit_id"]]
            c[lab if lab != "__NA__" else "ambiguous"] += 1
        items.append(c)
    fk = fleiss_kappa(items) if len(raters) >= 2 else float("nan")

    # per (komórka × model) % deterministyczny + majority vote
    by_cell = collections.defaultdict(lambda: collections.defaultdict(list))
    majority = {}
    for row in rows:
        votes = [per_model[m][row["audit_id"]] for m in raters]
        votes = [v if v != "__NA__" else "ambiguous" for v in votes]
        maj = collections.Counter(votes).most_common(1)[0][0]
        majority[row["audit_id"]] = maj
        src = key_map.get(row["source_code"], row["source_code"])
        cell = f"{src}_class{row['class_id']}"
        for m, v in zip(raters, votes):
            by_cell[cell][m].append(v)

    cells = {}
    for cell, perm in by_cell.items():
        n = len(next(iter(perm.values())))
        permodel = {}
        for m, labs in perm.items():
            det = sum(1 for x in labs if x in DET)
            permodel[m] = {"deterministic_pct": 100 * det / n,
                           "dominant": collections.Counter(labs).most_common(1)[0]}
        maj_labs = [majority[r["audit_id"]] for r in rows
                    if key_map.get(r["source_code"], r["source_code"]) + f"_class{r['class_id']}" == cell]
        det_maj = sum(1 for x in maj_labs if x in DET)
        cells[cell] = {
            "n": n,
            "per_model": permodel,
            "majority_deterministic_pct": 100 * det_maj / len(maj_labs),
            "majority_dominant": collections.Counter(maj_labs).most_common(1)[0],
            "majority_retain": det_maj / len(maj_labs) >= 0.9,
        }

    # zgodność każdego modelu z zarejestrowanym Haiku t1
    vs_haiku = {}
    if haiku:
        for m in raters:
            ag = sum(1 for r in rows if per_model[m][r["audit_id"]] == haiku.get(r["audit_id"]))
            vs_haiku[m] = ag / len(rows)

    verdict = {
        "script": "p1_e6_panel_llm.py",
        "status": "EXPLORATORY §E8 inter-rater (NIE zastępuje zarejestrowanego intra-rater Haiku)",
        "date": date.today().isoformat(),
        "panel": raters, "dropped_models": dropped,
        "n_records": len(rows), "temperature": TEMPERATURE,
        "fleiss_kappa_interrater": fk,
        "cells": cells,
        "agreement_vs_registered_haiku_t1": vs_haiku,
        "is_dry_run": bool(args.limit),
    }
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"p1_e6_panel_verdict{suffix}.json").write_text(
        json.dumps(verdict, indent=2, ensure_ascii=False), encoding="utf-8")
    C.log(f"Fleiss κ inter-rater = {fk:.3f} | panel={len(raters)} | dropped={dropped}")
    for cell, d in cells.items():
        C.log(f"  {cell}: majority {d['majority_deterministic_pct']:.0f}% det "
              f"({d['majority_dominant'][0]}) retain={d['majority_retain']}")
    C.log("Zapisano results/p1_e6_panel_verdict.json")


def _write(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


if __name__ == "__main__":
    main()
