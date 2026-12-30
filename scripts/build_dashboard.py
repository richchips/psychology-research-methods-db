#!/usr/bin/env python3
"""Generate the standalone docs/index.html interactive visual timeline from data/*.json."""

from __future__ import annotations

import json
from pathlib import Path


def main() -> None:
  repo = Path(__file__).resolve().parent.parent
  data_dir = repo / "data"
  docs_dir = repo / "docs"
  docs_dir.mkdir(parents=True, exist_ok=True)

  studies = json.loads((data_dir / "studies.json").read_text(encoding="utf-8"))
  trends_raw = json.loads((data_dir / "method_trends.json").read_text(encoding="utf-8"))
  taxonomy_raw = json.loads((data_dir / "methods_taxonomy.json").read_text(encoding="utf-8"))
  logs = json.loads((data_dir / "weekly_logs.json").read_text(encoding="utf-8"))

  trends_compact = {
      "years": trends_raw["years"],
      "totals": [trends_raw["total_psychology_by_year"][str(y)] for y in trends_raw["years"]],
      "series": [
          {
              "id": s["id"],
              "label": s["label"],
              "group": s.get("group", "core"),
              "counts": [p["count"] for p in s["points"]],
              "per10k": [p["per_10k"] for p in s["points"]],
          }
          for s in trends_raw["series"]
      ],
  }

  tax_compact = {
      "designs": [
          {"name": d["name"], "era": d["emergence_era"], "tools": d["common_tools"]}
          for d in taxonomy_raw["research_designs"]
      ],
      "stats": [
          {"name": s["name"], "era": s["emergence_era"], "tools": s["common_tools"]}
          for s in taxonomy_raw["statistical_methods"]
      ],
  }

  latest_run = logs[0] if logs else {"run_date": "N/A", "iso_week": "N/A"}

  # Use the artifact template from the companion HTML or inline self-contained standalone CSS
  template_path = Path(__file__).resolve().parent / "dashboard_template.html"
  html = template_path.read_text(encoding="utf-8")
  html = html.replace("__TRENDS_JSON__", json.dumps(trends_compact))
  html = html.replace("__STUDIES_JSON__", json.dumps(studies))
  html = html.replace("__TAXONOMY_JSON__", json.dumps(tax_compact))
  html = html.replace("__LOGS_JSON__", json.dumps(logs))
  html = html.replace("__LAST_UPDATED__", f"{latest_run['run_date']} ({latest_run['iso_week']})")

  out_file = docs_dir / "index.html"
  out_file.write_text(html, encoding="utf-8")
  print(f"Generated {out_file} ({len(studies)} studies, {len(logs)} weekly logs)")


if __name__ == "__main__":
  main()
