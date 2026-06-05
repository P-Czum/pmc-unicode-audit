#!/usr/bin/env python3
"""P1 „Normalizacja" — wspólna warstwa akwizycji dla pre-screenu i zbiórki.

Reguły zgodne z `submission/osf_p1_prereg.md` (źródło prawdy) i
`docs/planning/p1_methodology_v3.md` (v3.2). Ten moduł NIE jest zamrożony hashem
w rejestracji — fetcher pisany na dzień zbiórki — ale MUSI implementować dokładnie
pre-zarejestrowane reguły (§F2).

Dlaczego osobny moduł: `p1_prescreen.py` i `p1_fetch.py` muszą budować operat 2024
i permutację (seed 20260603) IDENTYCZNIE, inaczej „walk włączonych" się rozjedzie.
Wspólny kod eliminuje ryzyko dryfu między skryptami.

Ekstrakcja abstraktów i detekcja codepointów: import z ZAMROŻONEGO `p1_extract_v1`.
"""
from __future__ import annotations

import csv
import hashlib
import http.client
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import date
from pathlib import Path
from typing import Iterator, Optional

from lxml import etree

# ---------- stałe pre-zarejestrowane ----------
SEED = 20260603
M_PRESCREEN = 500
GREEK_CLASS_ID = 3
GREEK_PRESCREEN_THRESHOLD = 0.09  # greka < 9% -> N=5000, inaczej N=4000
N_IF_THIN = 5000
N_IF_THICK = 4000

# NCBI przeniósł oa_file_list.csv do pub/pmc/deprecated/ (reorg 2026; legacy znika VIII.2026).
# To TEN SAM plik (te same kolumny, Last-Modified = dzień zbiórki) — patrz p1_deviations.md.
OPERAT_URL = "https://ftp.ncbi.nlm.nih.gov/pub/pmc/deprecated/oa_file_list.csv"

# Typy artykułów WŁĄCZANE: dokładnie research-article (prereg §C2).
INCLUDED_ARTICLE_TYPE = "research-article"

# ---------- ścieżki ----------
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW_RUN = ROOT / "data" / "raw" / "p1_run"
PROCESSED = ROOT / "data" / "processed"
LOGS = ROOT / "logs"
ENV_FILE = ROOT / ".env"

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

# Kontakt do polite-pool API (Crossref/OpenAlex) — etykieta, nie sekret.
CONTACT_EMAIL = "przemek.czuma@gmail.com"

# SHA-256 zamrożonych załączników z rejestracji OSF (prereg §I). Sprawdzane na starcie
# każdego biegu — łapie przypadkową edycję pliku związanego hashem.
FROZEN_HASHES = {
    "code/p1_extract_v1.py":
        "709f643e08d70bf7483890961f2ac504f1ae6efea954f0ae4c5557f9f799211f",
    "code/p1_codepoints_v1.csv":
        "9c61249e4ec923913bfa77c91e3a7af98ca85ee0b4fddf408071d8ba8e6ad622",
    "code/test_p1_extract_v1.py":
        "66c5356a2a2385239e2b2b685a75eee17dd0264b519fd853ec5243ebb91ac99a",
    "docs/planning/p1_methodology_v3.md":
        "5e21b5cb49630bcdaaa17769f93b3dcbdd3afc0fd623ec83630ebfe642c273a0",
    "docs/planning/p1_codepoint_list.md":
        "b14aaba9cb0cff18b5d58a8a673d398404882231a485a09f49aa844374f76df3",
}


def verify_frozen(strict: bool = True) -> dict[str, tuple[bool, str]]:
    """Porównanie plików zamrożonych z hashami z rejestracji. strict -> RuntimeError przy rozjeździe."""
    out: dict[str, tuple[bool, str]] = {}
    for rel, expected in FROZEN_HASHES.items():
        p = ROOT / rel
        actual = sha256_file(p) if p.exists() else "MISSING"
        out[rel] = (actual == expected, actual)
    bad = [r for r, (ok, _) in out.items() if not ok]
    if strict and bad:
        raise RuntimeError(
            "Zamrożone pliki rozjechały się z rejestracją OSF §I: "
            + ", ".join(bad) + " — NIE kontynuuj zbiórki.")
    return out


# ---------- środowisko ----------
def load_env() -> dict[str, str]:
    """Wczytanie kluczy z `.env` (KEY=VALUE, # = komentarz). Bez zależności zewn."""
    env: dict[str, str] = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


_ENV = load_env()
NCBI_API_KEY = _ENV.get("NCBI_API_KEY", "")


def sha256_file(path: Path) -> str:
    """Zwrócenie SHA-256 pliku (czytane porcjami, bez ładowania całości)."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    """Zapis tmp -> rename. Przerwanie (Ctrl-C) nie zostawia pliku uszkodzonego w połowie."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


# ---------- rate limiting (per host) ----------
_last_call: dict[str, float] = {}
_MIN_INTERVAL = {
    "eutils.ncbi.nlm.nih.gov": 0.11,          # ~9 req/s (limit 10 z kluczem)
    "www.ncbi.nlm.nih.gov": 0.35,             # ID converter ~3 req/s
    "api.crossref.org": 0.40,
    "api.openalex.org": 0.20,
    "api.semanticscholar.org": 1.10,          # ostrożnie (bez klucza ~1 req/s)
}


def _throttle(host: str) -> None:
    interval = _MIN_INTERVAL.get(host, 0.5)
    now = time.monotonic()
    prev = _last_call.get(host, 0.0)
    wait = interval - (now - prev)
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.monotonic()


# ---------- HTTP z retry (§F2: 4× exp backoff 1,2,4,8 s; 4xx bez retry) ----------
class FetchResult:
    """Wynik pobrania: (body bytes lub None) + powód non-eligible (C-4)."""

    __slots__ = ("body", "status", "reason")

    def __init__(self, body: Optional[bytes], status: Optional[int], reason: str):
        self.body = body
        self.status = status            # kod HTTP (lub None gdy sieć/timeout)
        self.reason = reason            # "ok" | "404" | "timeout" | "http_4xx" | "error"


def http_get(url: str, *, timeout: float = 60.0, accept: str = "") -> FetchResult:
    """Pobranie URL z retry. Zwraca FetchResult; rozróżnia 404/4xx/timeout (C-4)."""
    host = url.split("/", 3)[2]
    headers = {"User-Agent": f"p1-normalizacja/1.0 (mailto:{CONTACT_EMAIL})"}
    if accept:
        headers["Accept"] = accept
    backoff = [1, 2, 4, 8]
    for attempt in range(5):  # 1 próba + 4 retry
        _throttle(host)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return FetchResult(resp.read(), resp.status, "ok")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return FetchResult(None, 404, "404")
            if 400 <= e.code < 500:
                return FetchResult(None, e.code, "http_4xx")  # 4xx bez retry
            last = ("http_5xx", e.code)                        # 5xx -> retry
        except (urllib.error.URLError, TimeoutError, ConnectionError,
                http.client.HTTPException, OSError):
            # IncompleteRead/urwane łącze w trakcie read() -> retry
            last = ("timeout", None)
        if attempt < 4:
            time.sleep(backoff[attempt])
    return FetchResult(None, last[1], "timeout" if last[0] == "timeout" else "error")


# ---------- operat (oa_file_list.csv) ----------
def download_operat(dest_dir: Path = RAW_RUN, *, snapshot: Optional[str] = None) -> dict:
    """Pobranie operatu PMC OA na dysk (idempotentne) + sha256 + data snapshotu.

    Zwraca manifest: {path, sha256, bytes, snapshot_date, url}.
    Idempotencja: jeśli plik docelowy już istnieje, NIE pobieram ponownie.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    snap = snapshot or date.today().isoformat()
    path = dest_dir / f"oa_file_list_{snap}.csv"
    if not path.exists():
        _resumable_download(OPERAT_URL, path)
    digest = sha256_file(path)
    return {
        "path": str(path),
        "sha256": digest,
        "bytes": path.stat().st_size,
        "snapshot_date": snap,
        "url": OPERAT_URL,
    }


def _resumable_download(url: str, final_path: Path, *, chunk: int = 1 << 20) -> None:
    """Pobranie dużego pliku z WZNOWIENIEM po zerwaniu łącza (HTTP Range).

    Stan trzymany w `<final>.part`; po zerwaniu dociąga od ostatniego bajtu, nie od zera.
    Final = atomowy rename po komplecie. Bezpieczne dla Ctrl-C (rerun wznawia z .part).
    """
    part = final_path.with_suffix(final_path.suffix + ".part")
    base_headers = {"User-Agent": f"p1-normalizacja/1.0 (mailto:{CONTACT_EMAIL})"}
    no_progress = 0
    while True:
        have = part.stat().st_size if part.exists() else 0
        headers = dict(base_headers)
        if have:
            headers["Range"] = f"bytes={have}-"
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=120) as resp:
                status = getattr(resp, "status", 200)
                if have and status == 200:        # serwer zignorował Range -> restart
                    have = 0
                cr = resp.headers.get("Content-Range")
                if cr and "/" in cr:
                    total = int(cr.rsplit("/", 1)[-1])
                elif resp.headers.get("Content-Length"):
                    total = have + int(resp.headers["Content-Length"])
                else:
                    total = None
                mode = "ab" if (have and status == 206) else "wb"
                start = have
                with open(part, mode) as f:
                    for block in iter(lambda: resp.read(chunk), b""):
                        f.write(block)
                        have += len(block)
                        if have // (50 << 20) != (have - len(block)) // (50 << 20):
                            tot = f"/{total >> 20} MB" if total else ""
                            log(f"  operat: {have >> 20} MB{tot}")
            if total is None or have >= total:
                break
            no_progress = 0 if have > start else no_progress + 1
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            log(f"  operat: przerwane ({type(e).__name__}); wznawiam od {(part.stat().st_size if part.exists() else 0) >> 20} MB...")
            no_progress += 1
            time.sleep(min(2 ** min(no_progress, 4), 16))
        if no_progress >= 8:
            raise RuntimeError("operat: 8 prób bez postępu — przerwij i sprawdź łącze")
    part.replace(final_path)


def iter_pool_2024(operat_path: str | Path) -> Iterator[dict]:
    """Strumieniowe przejście operatu; yield rekordów z rokiem 2024 w Citation.

    Kolumny: File, Article Citation, Accession ID, Last Updated, PMID, License.
    Filtr roku = 4-cyfrowy token 2024 jako całe słowo w Article Citation (prereg §C2).
    NIE ładuję całego pliku do RAM.
    """
    with open(operat_path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        cit_key = _match_key(reader.fieldnames, "Citation")
        pmcid_key = _match_key(reader.fieldnames, "Accession")
        pmid_key = _match_key(reader.fieldnames, "PMID")
        lic_key = _match_key(reader.fieldnames, "License")
        for row in reader:
            citation = row.get(cit_key, "") or ""
            if not _has_year_token(citation, "2024"):
                continue
            yield {
                "pmcid": (row.get(pmcid_key, "") or "").strip(),
                "pmid": (row.get(pmid_key, "") or "").strip(),
                "license": (row.get(lic_key, "") or "").strip(),
                "citation": citation,
            }


def _match_key(fieldnames, needle: str) -> str:
    """Dopasowanie nazwy kolumny po fragmencie (operat bywa z wariantami nagłówka)."""
    for fn in fieldnames or []:
        if needle.lower() in fn.lower():
            return fn
    raise KeyError(f"Brak kolumny zawierającej '{needle}' w {fieldnames}")


def _has_year_token(text: str, year: str) -> bool:
    """True jeśli `year` występuje jako oddzielony niecyframi token (np. '. 2024 ')."""
    i = text.find(year)
    while i != -1:
        before = text[i - 1] if i > 0 else ""
        after = text[i + 4] if i + 4 < len(text) else ""
        if not before.isdigit() and not after.isdigit():
            return True
        i = text.find(year, i + 1)
    return False


def build_pool(operat_path: str | Path) -> list[dict]:
    """Pełna, uporządkowana pula 2024 (kolejność = kolejność w pliku = deterministyczna)."""
    return list(iter_pool_2024(operat_path))


def permuted_order(n: int, seed: int = SEED):
    """Deterministyczna permutacja indeksów 0..n-1 (numpy Generator = stabilny między wersjami)."""
    import numpy as np
    return np.random.default_rng(seed).permutation(n)


# ---------- fetch JATS (cache idempotentny) ----------
def numeric_pmcid(pmcid: str) -> str:
    """'PMC1234567' -> '1234567' (efetch db=pmc oczekuje liczby)."""
    return pmcid[3:] if pmcid.upper().startswith("PMC") else pmcid


def _record_dir(pmcid: str) -> Path:
    d = RAW_RUN / pmcid
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch_jats(pmcid: str) -> Optional[bytes]:
    """Pobranie surowego JATS (efetch db=pmc), cache do {PMCID}/jats.xml. None gdy fail.

    Idempotentne: istniejący niepusty plik cache jest reużywany (frozen snapshot).
    """
    path = _record_dir(pmcid) / "jats.xml"
    if path.exists() and path.stat().st_size > 0:
        return path.read_bytes()
    key = f"&api_key={NCBI_API_KEY}" if NCBI_API_KEY else ""
    url = (f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
           f"?db=pmc&id={numeric_pmcid(pmcid)}&retmode=xml{key}")
    res = http_get(url)
    if res.body is None:
        return None
    # efetch potrafi zwrócić 200 z <pmc-articleset/> (brak treści) lub <error>.
    if b"<article" not in res.body:
        return None
    atomic_write(path, res.body)
    return res.body


# ---------- inclusion test (research-article ∧ EN; prereg §C2) ----------
def _article_element(root):
    """Lokalizacja elementu <article> (efetch zwraca <pmc-articleset><article>...)."""
    if root is None:
        return None
    tag = root.tag
    if isinstance(tag, str) and tag.split("}")[-1] == "article":
        return root
    return root.find(".//{*}article")


def _parse(xml: bytes):
    parser = etree.XMLParser(recover=True, resolve_entities=True, huge_tree=True)
    try:
        return etree.fromstring(xml, parser=parser)
    except etree.XMLSyntaxError:
        return None


def jats_article_type(jats: bytes) -> Optional[str]:
    art = _article_element(_parse(jats))
    return None if art is None else (art.get("article-type") or "").strip().lower()


def jats_lang(jats: bytes) -> Optional[str]:
    art = _article_element(_parse(jats))
    if art is None:
        return None
    return (art.get(XML_LANG) or "").strip().lower() or None


def jats_doi(jats: bytes) -> Optional[str]:
    """DOI z JATS: <article-meta>/<article-id pub-id-type="doi">. None gdy brak."""
    art = _article_element(_parse(jats))
    if art is None:
        return None
    for am in art.iter("{*}article-meta"):
        for aid in am.iter("{*}article-id"):
            if (aid.get("pub-id-type") or "").lower() == "doi" and aid.text:
                return aid.text.strip()
        break
    return None


def fetch_pubmed_language(pmid: str) -> Optional[str]:
    """MEDLINE <Language> dla fallbacku języka (cache do {?}/...). Zwraca np. 'eng' lub None."""
    if not pmid:
        return None
    key = f"&api_key={NCBI_API_KEY}" if NCBI_API_KEY else ""
    url = (f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
           f"?db=pubmed&id={pmid}&rettype=abstract&retmode=xml{key}")
    res = http_get(url)
    if res.body is None:
        return None
    root = _parse(res.body)
    if root is None:
        return None
    el = root.find(".//{*}Language")
    return (el.text or "").strip().lower() if el is not None and el.text else None


def is_included(jats: bytes, pmid: str = "") -> bool:
    """Kryterium włączenia: article-type==research-article ∧ angielski.

    Angielski: JATS xml:lang zaczyna się od 'en' (autorytatywne). Gdy xml:lang
    brak/pusty: fallback MEDLINE Language=eng (wymaga PMID). Bez żadnego z dwóch
    sygnałów -> wykluczenie (nie da się potwierdzić). Deterministyczne na frozen snapshot.
    """
    if jats_article_type(jats) != INCLUDED_ARTICLE_TYPE:
        return False
    lang = jats_lang(jats)
    if lang is not None:
        return lang.startswith("en")
    return fetch_pubmed_language(pmid) == "eng"


# ---------- Wilson score CI (prereg §E2, PRIMARY) ----------
def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """95% Wilson score interval bez korekty ciągłości. (nan,nan) gdy n==0."""
    import math
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / den
    return (center - half, center + half)


def log(msg: str) -> None:
    """Prosty stderr log z timestampem."""
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)
