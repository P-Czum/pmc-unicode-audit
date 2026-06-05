#!/usr/bin/env python3
"""SKRYPT 3 — analiza (§E). Python (ratyfikacja Cowork: statsmodels Wilson/CP + BH; bez R/survey).

Wejście:  data/processed/p1_matrix_long.csv + p1_coverage.csv
Wyjście:  results/tables/*.csv, results/figures/p1_three_layer.png, results/p1_summary.json,
          results/tables/p1_mechanism_audit_export.csv (+ _key.csv).

Klasy PRIMARY = 1,2,3,5. Klasa 4 = upstream (RQ4, osobno). Klasa 6 = exploratory.
CI: Wilson (PRIMARY) + Clopper-Pearson (sensitivity). Reguła decyzyjna na conditional:
  loss = górny CI<5%; faithful = dolny CI>90%; partial inaczej; floor eligible-n≥75.
FDR (BH): sensitivity nad 16 komórkami (4×4) — jednostronny test dwumianowy H0: p≥5%
  (operacjonalizacja reguły loss; prereg §E5 nie pinuje testu — patrz p1_deviations.md).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint

import p1_common as C

PRIMARY_CLASSES = [1, 2, 3, 5]
CLASS_LABEL = {1: "typographic", 2: "math", 3: "greek", 4: "subsuper",
               5: "whitespace", 6: "misc"}
SOURCES = ["pubmed", "crossref", "openalex", "s2"]
LOSS_P0 = 0.05
FAITHFUL_P0 = 0.90
FLOOR_N = 75
RESULTS = C.ROOT / "results"
TABLES = RESULTS / "tables"
FIGURES = RESULTS / "figures"


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    return tuple(proportion_confint(k, n, alpha=0.05, method="wilson"))


def clopper(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    return tuple(proportion_confint(k, n, alpha=0.05, method="beta"))


def verdict(k: int, n: int) -> str:
    if n < FLOOR_N:
        return "insufficient"
    lo, hi = wilson(k, n)
    if hi < 0.05:
        return "loss"          # wymaga jeszcze potwierdzenia mechanizmu (E6)
    if lo > 0.90:
        return "faithful"
    return "partial"


def load_paper_class(matrix_path: Path) -> pd.DataFrame:
    """Agregacja matrix_long do poziomu (pmcid, source, class_id)."""
    df = pd.read_csv(matrix_path)
    g = (df.groupby(["pmcid", "source", "class_id"])
           .agg(jats_class_present=("jats_present", "max"),
                source_class_present=("source_present", "max"),
                source_eligible=("source_eligible", "max"))
           .reset_index())
    return g


def analyze(matrix_path: Path, coverage_path: Path, suffix: str = "") -> dict:
    TABLES.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    pc = load_paper_class(matrix_path)
    cov = pd.read_csv(coverage_path)
    n_papers = pc["pmcid"].nunique()

    funnel, rq1a, rq1b, manski = [], [], [], []
    fdr_cells = []
    for cls in PRIMARY_CLASSES:
        sub = pc[pc["class_id"] == cls]
        jats_pos = sub.groupby("pmcid")["jats_class_present"].max()
        n_jats_pos = int((jats_pos == 1).sum())
        funnel.append({"class_id": cls, "class": CLASS_LABEL[cls],
                       "N": n_papers, "jats_positive": n_jats_pos})
        for src in SOURCES:
            s = sub[sub["source"] == src]
            jp = s[s["jats_class_present"] == 1]
            # conditional (RQ1a)
            elig = jp[jp["source_eligible"] == 1]
            n_cond = len(elig)
            k_cond = int((elig["source_class_present"] == 1).sum())
            lo_w, hi_w = wilson(k_cond, n_cond)
            lo_c, hi_c = clopper(k_cond, n_cond)
            v = verdict(k_cond, n_cond)
            rq1a.append({"class_id": cls, "class": CLASS_LABEL[cls], "source": src,
                         "k": k_cond, "n_eligible": n_cond,
                         "rate": k_cond / n_cond if n_cond else float("nan"),
                         "wilson_lo": lo_w, "wilson_hi": hi_w,
                         "cp_lo": lo_c, "cp_hi": hi_c,
                         "below_floor": n_cond < FLOOR_N, "verdict": v})
            # end-to-end (RQ1b): mianownik = wszystkie jats_class_present
            n_e2e = len(jp)
            k_e2e = int(((jp["source_eligible"] == 1) &
                         (jp["source_class_present"] == 1)).sum())
            lo_e, hi_e = wilson(k_e2e, n_e2e)
            rq1b.append({"class_id": cls, "class": CLASS_LABEL[cls], "source": src,
                         "k": k_e2e, "n_jats_pos": n_e2e,
                         "rate": k_e2e / n_e2e if n_e2e else float("nan"),
                         "wilson_lo": lo_e, "wilson_hi": hi_e})
            # FDR cell: jednostronny test loss H0 p>=0.05
            if n_cond > 0:
                p_loss = binomtest(k_cond, n_cond, LOSS_P0, alternative="less").pvalue
            else:
                p_loss = float("nan")
            fdr_cells.append({"class_id": cls, "source": src,
                              "k": k_cond, "n": n_cond, "p_loss": p_loss})
            # Manski (tylko Crossref): bounds end-to-end z uwagi na missingness
            if src == "crossref" and n_e2e > 0:
                missing = int((jp["source_eligible"] == 0).sum())
                lower = k_e2e / n_e2e
                upper = (k_e2e + missing) / n_e2e
                manski.append({"class_id": cls, "class": CLASS_LABEL[cls],
                               "n_jats_pos": n_e2e, "preserved": k_e2e,
                               "missing": missing,
                               "manski_lower": lower, "manski_upper": upper})

    rq1a_df = pd.DataFrame(rq1a)
    rq1b_df = pd.DataFrame(rq1b)

    # decision table 4×4
    dec = rq1a_df.pivot(index="class", columns="source", values="verdict")

    # FDR BH sensitivity nad 16 komórkami
    fdr_df = pd.DataFrame(fdr_cells)
    mask = fdr_df["p_loss"].notna()
    fdr_df["p_loss_bh"] = np.nan
    if mask.any():
        fdr_df.loc[mask, "p_loss_bh"] = multipletests(
            fdr_df.loc[mask, "p_loss"], method="fdr_bh")[1]
    fdr_df["loss_bh_sig"] = fdr_df["p_loss_bh"] < 0.05

    # RQ2 coverage per source
    cov_rows = []
    for src in SOURCES:
        cs = cov[cov["source"] == src]
        n = cs["pmcid"].nunique()
        k = int((cs["abstract_nonempty"] == 1).sum())
        lo, hi = wilson(k, n)
        cov_rows.append({"source": src, "k_nonempty": k, "n": n,
                         "coverage": k / n if n else float("nan"),
                         "wilson_lo": lo, "wilson_hi": hi})
    cov_df = pd.DataFrame(cov_rows)

    # Crossref publisher breakdown (exploratory): grupy ≥2% próby, reszta Other
    crx = cov[cov["source"] == "crossref"].copy()
    crx["publisher"] = crx["publisher"].fillna("").replace("", "(none)")
    share = crx["publisher"].value_counts(normalize=True)
    big = set(share[share >= 0.02].index)
    crx["pub_group"] = crx["publisher"].where(crx["publisher"].isin(big), "Other")
    pub_df = (crx.groupby("pub_group")
                 .agg(n=("pmcid", "nunique"),
                      coverage=("abstract_nonempty", "mean"))
                 .reset_index().sort_values("n", ascending=False))

    # zapis tabel
    funnel_df = pd.DataFrame(funnel)
    funnel_df.to_csv(TABLES / f"p1_funnel{suffix}.csv", index=False)
    rq1a_df.to_csv(TABLES / f"p1_rq1a_conditional{suffix}.csv", index=False)
    rq1b_df.to_csv(TABLES / f"p1_rq1b_endtoend{suffix}.csv", index=False)
    cov_df.to_csv(TABLES / f"p1_rq2_coverage{suffix}.csv", index=False)
    pub_df.to_csv(TABLES / f"p1_crossref_publisher{suffix}.csv", index=False)
    pd.DataFrame(manski).to_csv(TABLES / f"p1_crossref_manski{suffix}.csv", index=False)
    dec.to_csv(TABLES / f"p1_decision_table{suffix}.csv")
    fdr_df.to_csv(TABLES / f"p1_fdr_sensitivity{suffix}.csv", index=False)

    # mechanism audit export (RQ3) — komórki loss
    loss_cells = rq1a_df[rq1a_df["verdict"] == "loss"][["class_id", "source"]]
    _export_mechanism(pc, loss_cells, suffix)

    _three_layer_figure(cov_df, rq1a_df, rq1b_df, suffix)

    summary = {
        "n_papers": int(n_papers),
        "primary_classes": PRIMARY_CLASSES,
        "decision_table": json.loads(dec.to_json()),
        "coverage": json.loads(cov_df.set_index("source")["coverage"].to_json()),
        "loss_cells": loss_cells.to_dict("records"),
        "fdr_loss_sig_cells": fdr_df[fdr_df["loss_bh_sig"]][["class_id", "source"]]
                              .to_dict("records"),
        "is_dry_run": bool(suffix),
    }
    (RESULTS / f"p1_summary{suffix}.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    C.log(f"Analiza zapisana (results/). loss cells: {len(loss_cells)}")
    return summary


def _export_mechanism(pc: pd.DataFrame, loss_cells: pd.DataFrame, suffix: str) -> None:
    """Eksport n=50 discordant per komórka loss (seed 20260603), źródło zaślepione kodem."""
    rng = np.random.default_rng(C.SEED)
    rows, key = [], []
    code_map = {}
    next_code = ord("A")
    for _, cell in loss_cells.iterrows():
        cls, src = int(cell["class_id"]), cell["source"]
        if src not in code_map:
            code_map[src] = chr(next_code); next_code += 1
        s = pc[(pc["class_id"] == cls) & (pc["source"] == src)]
        disc = s[(s["jats_class_present"] == 1) & (s["source_eligible"] == 1) &
                 (s["source_class_present"] == 0)]["pmcid"].tolist()
        if len(disc) > 50:
            disc = list(rng.choice(disc, 50, replace=False))
        for pmcid in disc:
            rows.append({"audit_id": f"{code_map[src]}{cls}_{pmcid}",
                         "pmcid": pmcid, "class_id": cls,
                         "source_code": code_map[src]})
    for src, code in code_map.items():
        key.append({"source_code": code, "source": src})
    pd.DataFrame(rows).to_csv(TABLES / f"p1_mechanism_audit_export{suffix}.csv", index=False)
    pd.DataFrame(key).to_csv(TABLES / f"p1_mechanism_audit_key{suffix}.csv", index=False)


def _three_layer_figure(cov_df, rq1a_df, rq1b_df, suffix: str) -> None:
    """Obraz 3-warstwowy: coverage → conditional → end-to-end (best-effort)."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    axes[0].bar(cov_df["source"], cov_df["coverage"])
    axes[0].set_title("Layer 1: coverage"); axes[0].set_ylim(0, 1)
    for ax, df, title in [(axes[1], rq1a_df, "Layer 2: conditional"),
                          (axes[2], rq1b_df, "Layer 3: end-to-end")]:
        piv = df.pivot(index="source", columns="class", values="rate")
        piv.plot(kind="bar", ax=ax, legend=(ax is axes[2]))
        ax.set_title(title); ax.set_ylim(0, 1)
    fig.tight_layout()
    fig.savefig(FIGURES / f"p1_three_layer{suffix}.png", dpi=120)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dryrun", action="store_true",
                    help="Użyj plików *_DRYRUN.csv (z dry-runu fetch).")
    args = ap.parse_args()
    suffix = "_DRYRUN" if args.dryrun else ""
    analyze(C.PROCESSED / f"p1_matrix_long{suffix}.csv",
            C.PROCESSED / f"p1_coverage{suffix}.csv", suffix)


if __name__ == "__main__":
    main()
