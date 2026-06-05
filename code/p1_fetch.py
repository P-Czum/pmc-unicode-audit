#!/usr/bin/env python3
"""SKRYPT 2 — zbiórka (§F2), wariant DISJOINT (ratyfikacja Cowork 2026-06-04).

Walk: jedna permutacja operatu 2024 (seed 20260603); prescreen zajął pierwsze 500
*included* — TUTAJ je POMIJAMY i zbieramy KOLEJNE N *included* (nakładanie 0).

Dla każdej włączonej pracy:
  - rozwiązanie ID: PMID (operat → ID Converter), DOI (JATS → ID Converter);
  - pobranie 5 endpointów (JATS z cache prescreenu/efetch; PubMed; Crossref; OpenAlex; S2),
    surowe odpowiedzi do data/raw/p1_run/{PMCID}/{source}.{xml|json} (idempotentnie);
  - ekstrakcja przez ZAMROŻONY p1_extract_v1; katalog non-eligible (C-4).

Wyjścia: p1_matrix_long.csv, p1_coverage.csv, p1_subsup_structural.csv,
p1_openalex_rawtoken.csv, p1_sample.json, logs/p1_fetch_manifest_<date>.json.

Uruchomienie:  python code/p1_fetch.py [--limit K]
  --limit: przetwórz tylko pierwsze K prac próby (dry-run; NIE do biegu właściwego).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Optional

import p1_common as C
import p1_extract_v1 as X

SOURCES = ["pubmed", "crossref", "openalex", "s2"]
DOI_SOURCES = {"crossref", "openalex", "s2"}  # wymagają DOI


# ========== ID resolution ==========
def idconv(pmcid: str) -> dict:
    """NCBI ID Converter: PMCID -> {pmid, doi}. Puste pola gdy brak/fail."""
    url = (f"https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/"
           f"?ids={pmcid}&format=json&tool=p1-normalizacja&email={C.CONTACT_EMAIL}")
    res = C.http_get(url, accept="application/json")
    if res.body is None:
        return {"pmid": "", "doi": ""}
    try:
        rec = (json.loads(res.body).get("records") or [{}])[0]
    except (json.JSONDecodeError, AttributeError, IndexError):
        return {"pmid": "", "doi": ""}
    # ID Converter potrafi zwrócić pmid jako int — koercja do str przed strip.
    return {"pmid": str(rec.get("pmid") or "").strip(),
            "doi": str(rec.get("doi") or "").strip()}


def resolve_ids(pmcid: str, pmid_operat: str, jats: bytes) -> dict:
    """PMID: operat → ID Converter. DOI: JATS → ID Converter. Zwraca {pmid, doi}."""
    pmid = pmid_operat.strip()
    doi = C.jats_doi(jats) or ""
    if not pmid or not doi:
        conv = idconv(pmcid)
        pmid = pmid or conv["pmid"]
        doi = doi or conv["doi"]
    return {"pmid": pmid, "doi": doi}


# ========== fetch endpointów (cache idempotentny) ==========
def _cache_path(pmcid: str, name: str) -> Path:
    d = C.RAW_RUN / pmcid
    d.mkdir(parents=True, exist_ok=True)
    return d / name


def _fetch_json(pmcid: str, fname: str, url: str) -> tuple[Optional[dict], str]:
    """Pobranie JSON z cache lub sieci. Zwraca (obiekt|None, reason fetch)."""
    path = _cache_path(pmcid, fname)
    if path.exists() and path.stat().st_size > 0:
        try:
            return json.loads(path.read_bytes()), "ok"
        except json.JSONDecodeError:
            pass
    res = C.http_get(url, accept="application/json")
    if res.body is None:
        return None, res.reason
    try:
        obj = json.loads(res.body)
    except json.JSONDecodeError:
        return None, "error"
    C.atomic_write(path, res.body)
    return obj, "ok"


def fetch_pubmed(pmcid: str, pmid: str) -> tuple[Optional[bytes], str]:
    if not pmid:
        return None, "no_id"
    path = _cache_path(pmcid, "pubmed.xml")
    if path.exists() and path.stat().st_size > 0:
        return path.read_bytes(), "ok"
    key = f"&api_key={C.NCBI_API_KEY}" if C.NCBI_API_KEY else ""
    url = (f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
           f"?db=pubmed&id={pmid}&rettype=abstract&retmode=xml{key}")
    res = C.http_get(url)
    if res.body is None:
        return None, res.reason
    C.atomic_write(path, res.body)
    return res.body, "ok"


def fetch_crossref(pmcid: str, doi: str) -> tuple[Optional[dict], str]:
    if not doi:
        return None, "no_id"
    url = f"https://api.crossref.org/works/{doi}?mailto={C.CONTACT_EMAIL}"
    return _fetch_json(pmcid, "crossref.json", url)


def fetch_openalex(pmcid: str, doi: str) -> tuple[Optional[dict], str]:
    if not doi:
        return None, "no_id"
    url = f"https://api.openalex.org/works/doi:{doi}?mailto={C.CONTACT_EMAIL}"
    return _fetch_json(pmcid, "openalex.json", url)


def fetch_s2(pmcid: str, doi: str) -> tuple[Optional[dict], str]:
    if not doi:
        return None, "no_id"
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{doi}?fields=abstract"
    return _fetch_json(pmcid, "s2.json", url)


def fetch_all(pmcid: str, ids: dict) -> tuple[dict, dict]:
    """Pobranie 4 źródeł. Zwraca (raw, fetch_reasons)."""
    pm, pm_r = fetch_pubmed(pmcid, ids["pmid"])
    cr, cr_r = fetch_crossref(pmcid, ids["doi"])
    oa, oa_r = fetch_openalex(pmcid, ids["doi"])
    s2, s2_r = fetch_s2(pmcid, ids["doi"])
    raw = {"pubmed": pm, "crossref": cr, "openalex": oa, "s2": s2}
    reasons = {"pubmed": pm_r, "crossref": cr_r, "openalex": oa_r, "s2": s2_r}
    return raw, reasons


# ========== ocena źródła (eligibility C-4 + ekstrakcja) ==========
def _crossref_message(cr: dict) -> dict:
    return cr.get("message", cr) if isinstance(cr, dict) else {}


def assess_sources(raw: dict, reasons: dict) -> tuple[dict, str]:
    """Per źródło: {text, eligible, reason}. Zwraca też publisher (z Crossref)."""
    out: dict[str, dict] = {}

    def finalize(src: str, fetch_reason: str, has_key: bool, text: Optional[str]):
        if fetch_reason != "ok":                      # no_id/404/timeout/http_4xx/error
            out[src] = {"text": None, "eligible": False, "reason": fetch_reason}
        elif not has_key:
            out[src] = {"text": None, "eligible": False, "reason": "missing_key"}
        elif not X.is_eligible(text):
            out[src] = {"text": None, "eligible": False, "reason": "empty"}
        else:
            out[src] = {"text": text, "eligible": True, "reason": "ok"}

    # PubMed
    pm = raw.get("pubmed")
    pm_text = X.extract_pubmed(pm) if pm else None
    finalize("pubmed", reasons["pubmed"], has_key=pm is not None, text=pm_text)

    # Crossref
    cr = raw.get("crossref")
    cr_msg = _crossref_message(cr) if cr else {}
    cr_has = isinstance(cr, dict) and "abstract" in cr_msg
    cr_text = X.extract_crossref(cr_msg.get("abstract")) if cr_has else None
    finalize("crossref", reasons["crossref"], has_key=cr_has, text=cr_text)
    publisher = (cr_msg.get("publisher") or "").strip() if cr else ""

    # OpenAlex (stan: tekst zrekonstruowany)
    oa = raw.get("openalex")
    oa_has = isinstance(oa, dict) and oa.get("abstract_inverted_index") is not None
    oa_text = X.reconstruct_openalex(oa.get("abstract_inverted_index")) if oa_has else None
    finalize("openalex", reasons["openalex"], has_key=oa_has, text=oa_text)

    # Semantic Scholar
    s2 = raw.get("s2")
    s2_has = isinstance(s2, dict) and s2.get("abstract") is not None
    s2_text = X.extract_s2(s2.get("abstract")) if s2_has else None
    finalize("s2", reasons["s2"], has_key=s2_has, text=s2_text)

    return out, publisher


# ========== budowa wierszy (PURE — testowalne offline) ==========
def build_paper_rows(pmcid: str, ids: dict, jats: bytes, raw: dict, reasons: dict) -> dict:
    """Zbudowanie wszystkich wierszy dla jednej pracy z surowych odpowiedzi (bez sieci)."""
    jats_text, structural_subsup = X.extract_jats(jats)
    jats_cc = X.count_codepoints(jats_text)["per_codepoint"]
    src, publisher = assess_sources(raw, reasons)

    src_cc = {s: (X.count_codepoints(src[s]["text"])["per_codepoint"]
                  if src[s]["eligible"] else None) for s in SOURCES}

    matrix_rows = []
    for s in SOURCES:
        elig = src[s]["eligible"]
        for c in X.CODEPOINTS:
            hexcp = c["hex"]
            jats_present = 1 if jats_cc[hexcp]["present"] else 0
            source_present = 1 if (elig and src_cc[s][hexcp]["present"]) else 0
            matrix_rows.append({
                "pmcid": pmcid, "pmid": ids["pmid"], "doi": ids["doi"],
                "domain": "", "publisher": publisher, "source": s,
                "codepoint": hexcp, "class_id": c["class_id"], "role": c["role"],
                "jats_present": jats_present, "source_present": source_present,
                "source_eligible": 1 if elig else 0,
            })

    coverage_rows = [{
        "pmcid": pmcid, "source": s,
        "abstract_nonempty": 1 if src[s]["eligible"] else 0,
        "reason": src[s]["reason"], "publisher": publisher,
    } for s in SOURCES]

    # RQ4: struktura sub/sup + Unicode sub/super (klasa 4) w JATS
    cls4 = [c["hex"] for c in X.CODEPOINTS if c["class_id"] == 4]
    uni_sub_present = sum(1 for h in cls4 if jats_cc[h]["present"])
    subsup_row = {
        "pmcid": pmcid, "structural_subsup_count": structural_subsup,
        "jats_unicode_subsup_distinct": uni_sub_present,
        "jats_unicode_subsup_any": 1 if uni_sub_present else 0,
    }

    # OpenAlex dwa stany: raw token (klucze inverted_index) vs tekst zrekonstruowany
    openalex_rows = []
    oa = raw.get("openalex")
    if isinstance(oa, dict) and oa.get("abstract_inverted_index") is not None:
        tokens_blob = " ".join(oa["abstract_inverted_index"].keys())
        recon_cc = src_cc["openalex"] if src["openalex"]["eligible"] else None
        for c in X.CODEPOINTS:
            raw_present = 1 if c["char"] in tokens_blob else 0
            recon_present = 1 if (recon_cc and recon_cc[c["hex"]]["present"]) else 0
            if raw_present or recon_present:
                openalex_rows.append({
                    "pmcid": pmcid, "codepoint": c["hex"],
                    "class_id": c["class_id"], "role": c["role"],
                    "raw_token_present": raw_present,
                    "reconstructed_present": recon_present,
                })

    return {
        "matrix": matrix_rows, "coverage": coverage_rows,
        "subsup": subsup_row, "openalex": openalex_rows,
        "publisher": publisher,
        "source_status": {s: src[s]["reason"] for s in SOURCES},
    }


# ========== budowa próby (walk DISJOINT) ==========
def build_sample(prescreen: dict, n_target: int, limit: int | None) -> list[dict]:
    """Walk permutacji; pomiń pierwsze 500 included (prescreen), zbierz KOLEJNE N included.

    Zwraca listę {pmcid, pmid_operat, jats}. Reużywa JATS z cache.
    """
    operat_path = prescreen["operat_path"]
    if C.sha256_file(Path(operat_path)) != prescreen["operat_sha256"]:
        raise RuntimeError("Operat na dysku ≠ sha256 z prescreenu — przerwij (D6).")
    prescreen_set = set(prescreen["prescreen_pmcids"])
    pool = C.build_pool(operat_path)
    order = C.permuted_order(len(pool), C.SEED)

    seen_included = 0
    sample: list[dict] = []
    skipped_prescreen = 0
    for idx in order:
        if len(sample) >= n_target:
            break
        rec = pool[int(idx)]
        pmcid = rec["pmcid"]
        if not pmcid:
            continue
        jats = C.fetch_jats(pmcid)
        if jats is None or not C.is_included(jats, rec["pmid"]):
            continue
        seen_included += 1
        if seen_included <= C.M_PRESCREEN:
            # integralność: pierwsze 500 included MUSZĄ być zbiorem prescreenu
            if pmcid in prescreen_set:
                skipped_prescreen += 1
            continue                                  # DISJOINT: pomiń prescreen
        sample.append({"pmcid": pmcid, "pmid_operat": rec["pmid"], "jats": jats})
        if limit is not None and len(sample) >= limit:
            break
        if len(sample) % 100 == 0:
            C.log(f"  próba {len(sample)}/{n_target} (included widziane={seen_included})")

    C.log(f"Próba zbudowana: n={len(sample)}, pominięto prescreen={skipped_prescreen}/"
          f"{C.M_PRESCREEN}, included widziane={seen_included}")
    return sample


# ========== zapis CSV ==========
def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)  # atomowy finał — przerwanie nie zostawia urwanego CSV


def run(limit: int | None) -> dict:
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    C.LOGS.mkdir(parents=True, exist_ok=True)
    C.verify_frozen()
    C.log("Zamrożone pliki §I: hash OK")

    pres_path = C.PROCESSED / "p1_prescreen_result.json"
    if not pres_path.exists():
        raise SystemExit("Brak p1_prescreen_result.json — uruchom najpierw p1_prescreen.py")
    prescreen = json.loads(pres_path.read_text(encoding="utf-8"))
    n_target = prescreen["N_chosen"] if limit is None else (limit if limit else 1)
    C.log(f"N_chosen={prescreen['N_chosen']} (target tego biegu={n_target})"
          + ("  [DRY-RUN]" if limit is not None else ""))

    sample = build_sample(prescreen, prescreen["N_chosen"], limit)

    matrix, coverage, subsup, openalex_rows = [], [], [], []
    sample_meta = []
    src_tally = {s: {} for s in SOURCES}
    overlap = 0
    pres_set = set(prescreen["prescreen_pmcids"])

    for i, item in enumerate(sample, 1):
        pmcid = item["pmcid"]
        if pmcid in pres_set:
            overlap += 1
        ids = resolve_ids(pmcid, item["pmid_operat"], item["jats"])
        raw, reasons = fetch_all(pmcid, ids)
        out = build_paper_rows(pmcid, ids, item["jats"], raw, reasons)
        matrix.extend(out["matrix"])
        coverage.extend(out["coverage"])
        subsup.append(out["subsup"])
        openalex_rows.extend(out["openalex"])
        sample_meta.append({"pmcid": pmcid, "pmid": ids["pmid"], "doi": ids["doi"],
                            "publisher": out["publisher"]})
        for s in SOURCES:
            r = out["source_status"][s]
            src_tally[s][r] = src_tally[s].get(r, 0) + 1
        if i % 50 == 0:
            C.log(f"  przetworzono {i}/{len(sample)}")

    suffix = "_DRYRUN" if limit is not None else ""
    _write_csv(C.PROCESSED / f"p1_matrix_long{suffix}.csv", matrix,
               ["pmcid", "pmid", "doi", "domain", "publisher", "source",
                "codepoint", "class_id", "role",
                "jats_present", "source_present", "source_eligible"])
    _write_csv(C.PROCESSED / f"p1_coverage{suffix}.csv", coverage,
               ["pmcid", "source", "abstract_nonempty", "reason", "publisher"])
    _write_csv(C.PROCESSED / f"p1_subsup_structural{suffix}.csv", subsup,
               ["pmcid", "structural_subsup_count",
                "jats_unicode_subsup_distinct", "jats_unicode_subsup_any"])
    _write_csv(C.PROCESSED / f"p1_openalex_rawtoken{suffix}.csv", openalex_rows,
               ["pmcid", "codepoint", "class_id", "role",
                "raw_token_present", "reconstructed_present"])
    (C.PROCESSED / f"p1_sample{suffix}.json").write_text(
        json.dumps(sample_meta, indent=2, ensure_ascii=False), encoding="utf-8")

    manifest = {
        "script": "p1_fetch.py",
        "seed": C.SEED,
        "snapshot_date": prescreen["snapshot_date"],
        "N_chosen": prescreen["N_chosen"],
        "n_sample": len(sample),
        "design": "DISJOINT (prescreen pominięty)",
        "overlap_with_prescreen": overlap,
        "operat_sha256": prescreen["operat_sha256"],
        "frozen_hashes": {k: v[1] for k, v in C.verify_frozen(strict=False).items()},
        "script_sha256": {
            "p1_common.py": C.sha256_file(C.HERE / "p1_common.py"),
            "p1_fetch.py": C.sha256_file(C.HERE / "p1_fetch.py"),
        },
        "per_source_status": src_tally,
        "is_dry_run": limit is not None,
    }
    mfest_path = C.LOGS / f"p1_fetch_manifest_{prescreen['snapshot_date']}{suffix}.json"
    mfest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    C.log(f"Zapisano matrix({len(matrix)}), coverage({len(coverage)}), manifest. overlap={overlap}")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None,
                    help="DRY-RUN: przetwórz tylko K prac próby (NIE do biegu właściwego).")
    args = ap.parse_args()
    try:
        run(args.limit)
    except KeyboardInterrupt:
        C.log("PRZERWANO. Surowe odpowiedzi są w cache (data/raw/p1_run/) — "
              "uruchom ponownie tę samą komendę, dociągnie tylko brakujące.")
        raise SystemExit(130)


if __name__ == "__main__":
    main()
