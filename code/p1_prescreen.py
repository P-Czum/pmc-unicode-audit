#!/usr/bin/env python3
"""SKRYPT 1 — pre-screen reguły n (D-1). Ustalenie N=4000 vs 5000 PRZED główną zbiórką.

Procedura (prereg §C3 / brief):
  1. Pobranie operatu PMC OA (oa_file_list.csv), zapis raw + sha256 + data snapshotu.
  2. Strumieniowy filtr roku 2024 -> pula (~700k PMCID).
  3. Permutacja puli (seed 20260603); walk: fetch JATS, inclusion (research-article ∧ EN),
     zbieranie WŁĄCZONYCH do M=500.
  4. Dla 500 włączonych: extract_jats + count_codepoints -> prevalence klasy 3 (greka) + Wilson CI.
  5. Decyzja: greka < 9% -> N=5000, inaczej N=4000. Zapis p1_prescreen_result.json.

Uruchomienie:  python code/p1_prescreen.py [--snapshot YYYY-MM-DD] [--limit-walk K]
  --limit-walk: bezpieczne dry-run (przerwij walk po K pozycjach puli; NIE do biegu właściwego).
"""
from __future__ import annotations

import argparse
import json

import p1_common as C
import p1_extract_v1 as X


def run(snapshot: str | None, limit_walk: int | None) -> dict:
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    C.LOGS.mkdir(parents=True, exist_ok=True)

    C.verify_frozen()  # integralność §I — abort gdy zamrożony plik się zmienił
    C.log("Zamrożone pliki §I: hash OK")

    C.log("Pobieranie/weryfikacja operatu PMC OA...")
    operat = C.download_operat(snapshot=snapshot)
    C.log(f"Operat: {operat['bytes']} B, sha256={operat['sha256'][:12]}…, "
          f"snapshot={operat['snapshot_date']}")

    C.log("Budowa puli 2024 (strumieniowo)...")
    pool = C.build_pool(operat["path"])
    C.log(f"Pula 2024: {len(pool)} rekordów")

    order = C.permuted_order(len(pool), C.SEED)

    included: list[dict] = []   # {pmcid, pmid, jats_bytes}
    walked = 0
    n_fetch_fail = 0
    for idx in order:
        if len(included) >= C.M_PRESCREEN:
            break
        if limit_walk is not None and walked >= limit_walk:
            break
        walked += 1
        rec = pool[int(idx)]
        pmcid = rec["pmcid"]
        if not pmcid:
            continue
        jats = C.fetch_jats(pmcid)
        if jats is None:
            n_fetch_fail += 1
            continue
        if not C.is_included(jats, rec["pmid"]):
            continue
        included.append({"pmcid": pmcid, "pmid": rec["pmid"], "jats": jats})
        if len(included) % 50 == 0:
            C.log(f"  włączonych {len(included)}/{C.M_PRESCREEN} (walk={walked})")

    n_included = len(included)
    C.log(f"Walk zakończony: walk={walked}, włączonych={n_included}, "
          f"fetch-fail={n_fetch_fail}")

    # prevalence greki (klasa 3) w JATS włączonych
    greek_pos = 0
    for item in included:
        text, _ = X.extract_jats(item["jats"])
        cc = X.count_codepoints(text)
        if cc["per_class"].get(C.GREEK_CLASS_ID, {}).get("any_present"):
            greek_pos += 1

    prevalence = greek_pos / n_included if n_included else float("nan")
    lo, hi = C.wilson_ci(greek_pos, n_included)
    n_chosen = C.N_IF_THIN if prevalence < C.GREEK_PRESCREEN_THRESHOLD else C.N_IF_THICK

    result = {
        "script": "p1_prescreen.py",
        "seed": C.SEED,
        "snapshot_date": operat["snapshot_date"],
        "operat_path": operat["path"],
        "operat_sha256": operat["sha256"],
        "operat_bytes": operat["bytes"],
        "pool_2024_size": len(pool),
        "M_target": C.M_PRESCREEN,
        "walk_positions_consumed": walked,
        "n_included": n_included,
        "n_fetch_fail": n_fetch_fail,
        "greek_class_id": C.GREEK_CLASS_ID,
        "greek_positive": greek_pos,
        "greek_prevalence": prevalence,
        "greek_prevalence_wilson95": [lo, hi],
        "greek_threshold": C.GREEK_PRESCREEN_THRESHOLD,
        "N_chosen": n_chosen,
        "prescreen_pmcids": [it["pmcid"] for it in included],
        "is_dry_run": limit_walk is not None,
    }

    out = C.PROCESSED / "p1_prescreen_result.json"
    if limit_walk is not None:
        out = C.PROCESSED / "p1_prescreen_result_DRYRUN.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    C.log(f"Zapisano {out.name}")
    C.log(f"WYNIK: greka {greek_pos}/{n_included} = {prevalence:.1%} "
          f"[{lo:.1%}, {hi:.1%}] -> N_chosen={n_chosen}"
          + ("  (DRY-RUN — niewiążące)" if limit_walk is not None else ""))
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=None,
                    help="Data snapshotu YYYY-MM-DD (domyślnie dziś). Spójna dla całego biegu.")
    ap.add_argument("--limit-walk", type=int, default=None,
                    help="DRY-RUN: zatrzymaj walk po K pozycjach puli (NIE do biegu właściwego).")
    args = ap.parse_args()
    try:
        run(args.snapshot, args.limit_walk)
    except KeyboardInterrupt:
        C.log("PRZERWANO. Operat i JATS są w cache (data/raw/p1_run/) — "
              "uruchom ponownie tę samą komendę, wznowi z cache.")
        raise SystemExit(130)


if __name__ == "__main__":
    main()
