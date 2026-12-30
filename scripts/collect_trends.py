# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "polite-http>=0.1.4",
#   "python-dotenv",
# ]
# ///
"""Collect 51-year (1975-2026) hasabstract-normalized publication trends for psychology research methods via PubMed."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pubmed_api  # noqa: E402

YEARS = [
    1975, 1980, 1985, 1990, 1995, 2000,
    2004, 2006, 2008, 2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024, 2026,
]

PSYCH_BASE = (
    '("psychology"[tiab] OR "psychological"[tiab] OR "Psychology"[mh] '
    'OR "Psychol Methods"[ta] OR "Behav Res Methods"[ta] OR "Psychol Sci"[ta] '
    'OR "J Pers Soc Psychol"[ta] OR "Clin Psychol Sci"[ta] OR "Psychol Bull"[ta] '
    'OR "Nat Hum Behav"[ta] OR "Br J Math Stat Psychol"[ta] OR "Psychon Bull Rev"[ta] '
    'OR "Perspect Psychol Sci"[ta] OR "Cognition"[ta] OR "Cogn Psychol"[ta] '
    'OR "Dev Psychol"[ta] OR "Child Dev"[ta] OR "Assessment"[ta] '
    'OR "J Psychopathol Clin Sci"[ta] OR "J Consult Clin Psychol"[ta] '
    'OR "J Appl Psychol"[ta] OR "Trends Cogn Sci"[ta]) AND hasabstract'
)

METHODS = [
    ("anova_nhst", "Classical ANOVA / ANCOVA", '("analysis of variance"[tiab] OR "anova"[tiab] OR "ancova"[tiab] OR "manova"[tiab])', "classical"),
    ("factor_analysis", "Factor Analysis (EFA / PCA)", '("factor analysis"[tiab] OR "principal component analysis"[tiab] OR "exploratory factor"[tiab])', "classical"),
    ("irt", "Item Response Theory (IRT)", '("item response theory"[tiab] OR "rasch model"[tiab] OR "rasch analysis"[tiab])', "classical"),
    ("meta_analysis", "Meta-Analysis & Systematic Review", '("meta-analysis"[tiab] OR "systematic review"[tiab])', "core"),
    ("sem", "Structural Equation Modeling (SEM)", '("structural equation"[tiab] OR "confirmatory factor analysis"[tiab])', "core"),
    ("mixed_effects", "Multilevel / Mixed-Effects Models", '("mixed-effects"[tiab] OR "linear mixed"[tiab] OR "multilevel model*"[tiab])', "core"),
    ("bayesian", "Bayesian Inference", '("bayesian"[tiab] OR "bayes factor"[tiab])', "core"),
    ("ml_nlp_llm", "Machine Learning & NLP/LLMs", '("machine learning"[tiab] OR "deep learning"[tiab] OR "large language model*"[tiab] OR "natural language processing"[tiab])', "emerging"),
    ("network_psych", "Network Psychometrics", '("network analysis"[tiab] OR "network psychometrics"[tiab] OR "gaussian graphical"[tiab])', "emerging"),
    ("causal_inf", "Causal Inference (DAGs/PS/IV)", '("causal inference"[tiab] OR "propensity score"[tiab] OR "directed acyclic graph*"[tiab] OR "mendelian randomization"[tiab])', "emerging"),
    ("ema_esm", "EMA / Experience Sampling", '("ecological momentary assessment"[tiab] OR "experience sampling"[tiab])', "emerging"),
    ("prereg_open", "Preregistration & Registered Reports", '("preregistered"[tiab] OR "pre-registered"[tiab] OR "registered report*"[tiab] OR "preregistration"[tiab])', "emerging"),
]


def get_pubmed_count(query: str) -> int:
  res = pubmed_api.global_database_discovery(query)
  if isinstance(res, dict) and "pubmed" in res and isinstance(res["pubmed"], int):
    return res["pubmed"]
  print(f"Warning: unexpected count response for {query}: {res}", file=sys.stderr)
  return 0


def main() -> None:
  repo_root = Path(__file__).resolve().parent.parent
  out_json = repo_root / "data" / "method_trends.json"
  out_csv = repo_root / "data" / "method_trends.csv"
  out_json.parent.mkdir(parents=True, exist_ok=True)

  rows = []
  totals = {}
  print("Fetching baseline hasabstract psychology publication counts (1975-2026)...", file=sys.stderr)
  for y in YEARS:
    q = f"{PSYCH_BASE} AND {y}[dp]"
    totals[y] = get_pubmed_count(q)
    print(f"  {y}: total_with_abstract={totals[y]}", file=sys.stderr)

  series = {}
  for key, label, clause, group in METHODS:
    print(f"Fetching series [{group}]: {label}...", file=sys.stderr)
    series[key] = {"id": key, "label": label, "group": group, "query": clause, "points": []}
    for y in YEARS:
      q = f"{PSYCH_BASE} AND {clause} AND {y}[dp]"
      cnt = get_pubmed_count(q)
      tot = totals[y]
      per_10k = round((cnt / tot) * 10000, 2) if tot > 0 else 0.0
      series[key]["points"].append({
          "year": y,
          "count": cnt,
          "total_psychology": tot,
          "per_10k": per_10k,
      })
      rows.append({
          "year": y,
          "method_id": key,
          "method_name": label,
          "method_group": group,
          "paper_count": cnt,
          "total_psychology_papers_with_abstract": tot,
          "rate_per_10k_papers": per_10k,
      })

  payload = {
      "source": "PubMed (NCBI E-utilities via pubmed_api.py, hasabstract-normalized)",
      "generated_at": "2026-12-30",
      "span": "1975-2026",
      "years": YEARS,
      "total_psychology_by_year": totals,
      "series": list(series.values()),
  }

  with open(out_json, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2)

  with open(out_csv, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=[
            "year",
            "method_id",
            "method_name",
            "method_group",
            "paper_count",
            "total_psychology_papers_with_abstract",
            "rate_per_10k_papers",
        ],
    )
    writer.writeheader()
    writer.writerows(rows)

  print(f"Saved {len(rows)} trend rows (1975-2026) to {out_json} and {out_csv}", file=sys.stderr)


if __name__ == "__main__":
  main()
