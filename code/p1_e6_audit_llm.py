#!/usr/bin/env python3
"""E6 — audyt mechanizmu audytorem LLM (jeden model, dwa ślepe przebiegi → intra-rater kappa).

Zgodne z osf_p1_prereg §E6 i docs/p1_deviations.md (tożsamość audytora = model językowy, nie człowiek).
Audytor = `claude-haiku-4-5` (oficjalny Anthropic SDK), temp=0, ślepy na źródło (widzi tylko A/B).
Każdy rekord = niezależne wywołanie (brak pamięci między rekordami i przebiegami). Przebiegi t1 i t2
to dwa osobne uruchomienia z czystym kontekstem → Cohen's kappa intra-rater (blind-duplicate).

Wejście:  data/processed/p1_e6_worksheet.csv (100 rekordów, source_code A/B — NIE nazwy API).
          KLUCZA p1_e6_key.json NIE otwieramy.
Wyjście:  data/processed/p1_e6_coding_t1.csv, p1_e6_coding_t2.csv (pod p1_e6_kappa.py),
          results/logs/p1_e6_llm_run_<date>.json (model string, temp, retry, ambiguous).

Uruchomienie:  python code/p1_e6_audit_llm.py [--limit K]   (--limit = dry-run na K rekordach)
"""
from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

import anthropic

import p1_common as C

MODEL = "claude-haiku-4-5"
TEMPERATURE = 0.0
MAX_TOKENS = 32

# 7 kategorii (zamrożone, §E6). Wartości wyjściowe: dokładnie te stringi, lowercase.
CATEGORIES = [
    "substitution", "deletion", "html-xml-stripping", "serialization-loss",
    "field-specific-normalization", "upstream-absent-in-api-source", "ambiguous",
]
CATSET = set(CATEGORIES)

WORKSHEET = C.PROCESSED / "p1_e6_worksheet.csv"
LOGS = C.ROOT / "results" / "logs"

SYSTEM_PROMPT = (
    "You are an auditor. For a single Unicode character, you are shown a JATS abstract "
    "snippet (ground truth — the character is marked between « and ») and an excerpt from a "
    "bibliographic API labelled only 'Source A' or 'Source B' (you do NOT know which API it is). "
    "Decide, from the evidence, the ONE mechanism by which that character was lost or altered "
    "between JATS and the API abstract. Choose exactly one of:\n"
    "- substitution — replaced by an ASCII character (e.g. minus− → hyphen-, curly quote → straight).\n"
    "- deletion — the character simply vanished, nothing in its place.\n"
    "- serialization-loss — lost through a serialization/tokenization format (e.g. a special space "
    "collapsed or dropped when reconstructing from an inverted index).\n"
    "- field-specific-normalization — present elsewhere but not in the abstract field (rare here).\n"
    "- html-xml-stripping — lost while stripping markup tags.\n"
    "- upstream-absent-in-api-source — the API simply does not contain that fragment at all.\n"
    "- ambiguous — the evidence does not allow a determination.\n"
    "Respond with ONLY the category name in lowercase, exactly as written above. No other text. "
    "Do not name or guess the API."
)


def build_user(row: dict) -> str:
    return (
        f"Character: {row.get('cp_name','')}\n"
        f"Codepoint(s) present in JATS: {row.get('codepoints_in_jats','')}\n"
        f"Codepoint present in API abstract: {row.get('codepoint_present_in_api','')}\n"
        f"JATS snippet (ground truth): {row.get('jats_snippet','')}\n"
        f"Source {row.get('source_code','')} abstract excerpt: {row.get('api_abstract_excerpt','')}\n"
        f"Codepoint state in API: {row.get('api_cp_desc','')}\n"
        f"Evidence summary: {row.get('summary','')}\n"
        "Mechanism (one category, lowercase):"
    )


def parse_category(text: str) -> str | None:
    """Walidacja odpowiedzi: dokładne dopasowanie lub jednoznaczny substring. Inaczej None."""
    t = text.strip().lower().strip(".").strip()
    if t in CATSET:
        return t
    hits = [c for c in CATEGORIES if c in t]
    return hits[0] if len(hits) == 1 else None


def classify(client: anthropic.Anthropic, row: dict) -> tuple[str, bool]:
    """Zwraca (kategoria, retried). Po 1 retry bez sukcesu -> 'ambiguous' (flaga)."""
    retried = False
    for attempt in range(2):
        resp = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            temperature=TEMPERATURE,
            system=[{"type": "text", "text": SYSTEM_PROMPT,
                     "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": build_user(row)}],
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        cat = parse_category(text)
        if cat is not None:
            return cat, retried
        retried = True
    return "ambiguous", True  # parse-failure -> ambiguous w mianowniku (konserwatywnie)


def run_pass(client, rows, pass_name: str) -> tuple[list[dict], dict]:
    col = f"mechanism_human_{pass_name}"
    out, n_retry, n_amb_fail = [], 0, 0
    for i, row in enumerate(rows, 1):
        cat, retried = classify(client, row)
        if retried:
            n_retry += 1
        out.append({"audit_id": row["audit_id"], col: cat})
        if i % 20 == 0:
            C.log(f"  {pass_name}: {i}/{len(rows)}")
    n_amb_fail = sum(1 for r in out if r[col] == "ambiguous")
    return out, {"retries": n_retry, "ambiguous": n_amb_fail}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="DRY-RUN: tylko K rekordów.")
    args = ap.parse_args()

    env = C.load_env()
    api_key = env.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise SystemExit("Brak ANTHROPIC_API_KEY w .env")
    client = anthropic.Anthropic(api_key=api_key)

    rows = list(csv.DictReader(open(WORKSHEET, encoding="utf-8")))
    if args.limit:
        rows = rows[:args.limit]
    C.log(f"Audyt LLM: {len(rows)} rekordów, model={MODEL}, temp={TEMPERATURE}"
          + ("  [DRY-RUN]" if args.limit else ""))

    # blinding self-check: prompt zbudowany TYLKO z kolumn arkusza (bez klucza). source_code = A/B.
    assert all(r["source_code"] in ("A", "B") for r in rows), "source_code musi być A/B"

    suffix = "_DRYRUN" if args.limit else ""
    LOGS.mkdir(parents=True, exist_ok=True)

    C.log("Przebieg t1...")
    t1, s1 = run_pass(client, rows, "t1")
    C.log("Przebieg t2 (niezależny, świeży kontekst)...")
    t2, s2 = run_pass(client, rows, "t2")

    # model string (rozwiązany) z ostatniej odpowiedzi — pobierz jednorazowo
    probe = client.messages.create(model=MODEL, max_tokens=4, temperature=0,
                                   messages=[{"role": "user", "content": "ok"}])
    resolved_model = probe.model

    _write(C.PROCESSED / f"p1_e6_coding_t1{suffix}.csv", t1,
           ["audit_id", "mechanism_human_t1"])
    _write(C.PROCESSED / f"p1_e6_coding_t2{suffix}.csv", t2,
           ["audit_id", "mechanism_human_t2"])

    log = {
        "script": "p1_e6_audit_llm.py",
        "date": date.today().isoformat(),
        "model_requested": MODEL,
        "model_resolved": resolved_model,
        "temperature_t1": TEMPERATURE,
        "temperature_t2": TEMPERATURE,
        "n_records": len(rows),
        "t1_retries": s1["retries"], "t1_ambiguous": s1["ambiguous"],
        "t2_retries": s2["retries"], "t2_ambiguous": s2["ambiguous"],
        "blinding_note": ("Prompt zbudowany wyłącznie z kolumn arkusza (source_code A/B). "
                          "Klucz p1_e6_key.json NIE otwierany. Uwaga: rekord z api_abstract_excerpt "
                          "zawierającym słowo 'PubMed' to TREŚĆ artykułu (autorzy przeszukiwali "
                          "PubMed jako bazę), nie etykieta źródła — nie zdradza A/B."),
        "is_dry_run": bool(args.limit),
    }
    (LOGS / f"p1_e6_llm_run_{log['date']}{suffix}.json").write_text(
        json.dumps(log, indent=2, ensure_ascii=False), encoding="utf-8")
    C.log(f"Zapisano coding t1/t2 + log. retry t1={s1['retries']} t2={s2['retries']}, "
          f"ambiguous t1={s1['ambiguous']} t2={s2['ambiguous']}")


def _write(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


if __name__ == "__main__":
    main()
