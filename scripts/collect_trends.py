# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "polite-http>=0.1.4",
#   "python-dotenv",
# ]
# ///
"""Collect biennial (2006-2026) publication volume trends for psychology research methods via PubMed."""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pubmed_api  # noqa: E402

YEARS = [2006, 2008, 2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024, 2026]

PSYCH_BASE = (
    '("psychology"[tiab] OR "psychological"[tiab] OR "Psychology"[mh] '
    'OR "Psychol Methods"[ta] OR "Behav Res Methods"[ta] OR "Psychol Sci"[ta] '
    'OR "J Pers Soc Psychol"[ta] OR "Clin Psychol Sci"[ta] OR "Psychol Bull"[ta] '
    'OR "Nat Hum Behav"[ta])'
)

METHODS = [
    ("bayesian", "Bayesian Inference", '("bayesian"[tiab] OR "bayes factor"[tiab])'),
    ("sem", "Structural Equation Modeling (SEM)", '("structural equation"[tiab] OR "confirmatory factor analysis"[tiab])'),
    ("mixed_effects", "Multilevel / Mixed-Effects Models", '("mixed-effects"[tiab] OR "linear mixed"[tiab] OR "multilevel model*"[tiab])'),
    ("ml_nlp_llm", "Machine Learning & NLP/LLMs", '("machine learning"[tiab] OR "deep learning"[tiab] OR "large language model*"[tiab] OR "natural language processing"[tiab])'),
    ("network_psych", "Network Psychometrics", '("network analysis"[tiab] OR "network psychometrics"[tiab] OR "gaussian graphical"[tiab])'),
    ("causal_inf", "Causal Inference (DAGs/PS/IV)", '("causal inference"[tiab] OR "propensity score"[tiab] OR "directed acyclic graph*"[tiab] OR "mendelian randomization"[tiab])'),
    ("ema_esm", "EMA / Experience Sampling", '("ecological momentary assessment"[tiab] OR "experience sampling"[tiab])'),
    ("prereg_open", "Preregistration & Registered Reports", '("preregistered"[tiab] OR "pre-registered"[tiab] OR "registered report*"[tiab] OR "preregistration"[tiab])'),
    ("meta_analysis", "Meta-Analysis & Systematic Review", '("meta-analysis"[tiab] OR "systematic review"[tiab])'),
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
  print("Fetching baseline psychology publication counts...", file=sys.stderr)
  for y in YEARS:
    q = f"{PSYCH_BASE} AND {y}[dp]"
    totals[y] = get_pubmed_count(q)
    print(f"  {y}: total={totals[y]}", file=sys.stderr)

  series = {}
  for key, label, clause in METHODS:
    print(f"Fetching series: {label}...", file=sys.stderr)
    series[key] = {"id": key, "label": label, "query": clause, "points": []}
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
          "paper_count": cnt,
          "total_psychology_papers": tot,
          "rate_per_10k_papers": per_10k,
      })

  payload = {
      "source": "PubMed (NCBI E-utilities via pubmed_api.py)",
      "generated_at": "2026-12-30",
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
            "paper_count",
            "total_psychology_papers",
            "rate_per_10k_papers",
        ],
    )
    writer.writeheader()
    writer.writerows(rows)

  print(f"Saved {len(rows)} trend rows to {out_json} and {out_csv}", file=sys.stderr)


if __name__ == "__main__":
  main()
