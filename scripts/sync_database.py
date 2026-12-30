#!/usr/bin/env python3
"""Export CSVs from JSON database and build a gsheets batch payload to sync all 4 tabs."""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

SPREADSHEET_ID = "1MQXzTZECtr_bD0LX8Swu7WmxTKxeQVX5EJu6-PUcCrE"

STUDY_HEADERS = [
    "Study ID",
    "Publication Date",
    "Year",
    "Title",
    "Authors",
    "Journal",
    "Subfield",
    "Research Design",
    "Statistical Methods",
    "Novel Method?",
    "New or Notable Techniques",
    "Open Science Practices",
    "Methodological Summary",
    "DOI URL",
    "PubMed URL",
    "Added Week",
    "Added Date",
]


def main() -> None:
  repo = Path(__file__).resolve().parent.parent
  data_dir = repo / "data"

  studies = json.loads((data_dir / "studies.json").read_text(encoding="utf-8"))
  trends = json.loads((data_dir / "method_trends.json").read_text(encoding="utf-8"))
  taxonomy = json.loads((data_dir / "methods_taxonomy.json").read_text(encoding="utf-8"))
  logs = json.loads((data_dir / "weekly_logs.json").read_text(encoding="utf-8"))

  # Ensure exact counts in initial log entry if needed
  if logs and logs[0].get("iso_week") == "2026-W53":
    logs[0]["papers_added"] = len(studies)
    logs[0]["novel_methods_flagged"] = sum(1 for s in studies if s.get("is_novel_method"))
    (data_dir / "weekly_logs.json").write_text(json.dumps(logs, indent=2) + "\n", encoding="utf-8")

  # 1. Export studies.csv
  studies_rows = [STUDY_HEADERS]
  for s in studies:
    row = [
        s["study_id"],
        s["publication_date"],
        str(s["publication_year"]),
        s["title"],
        s["authors"],
        s["journal"],
        s["subfield"],
        s["research_design"],
        "; ".join(s.get("statistical_methods", [])),
        "Yes" if s.get("is_novel_method") else "No",
        s.get("new_or_notable_techniques", ""),
        s.get("open_science_practices", ""),
        s.get("summary", ""),
        s.get("doi_url", ""),
        s.get("source_url", ""),
        s.get("added_week", ""),
        s.get("added_date", ""),
    ]
    studies_rows.append(row)

  with open(data_dir / "studies.csv", "w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows(studies_rows)

  # 2. Pivot Method_Trends for charting in Google Sheets (Year in col A, rate per 10k for each method in cols B..J, plus raw counts below)
  years = trends["years"]
  series_list = trends["series"]
  trend_headers = ["Year", "Total Psych Papers (with Abstract)"] + [f"{s['label']} (per 10k)" for s in series_list]
  trends_rows = [trend_headers]
  totals = trends["total_psychology_by_year"]
  for idx, y in enumerate(years):
    row = [str(y), str(totals[str(y)])]
    for s in series_list:
      row.append(str(s["points"][idx]["per_10k"]))
    trends_rows.append(row)

  # Add raw count table underneath
  trends_rows.append([])
  trends_rows.append(["Year (Raw Counts)", "Total Psych Papers (with Abstract)"] + [f"{s['label']} (count)" for s in series_list])
  for idx, y in enumerate(years):
    row = [str(y), str(totals[str(y)])]
    for s in series_list:
      row.append(str(s["points"][idx]["count"]))
    trends_rows.append(row)

  # 3. Methods_Taxonomy rows with live count in DB
  design_counts = {}
  stat_counts = {}
  for s in studies:
    d = s["research_design"]
    design_counts[d] = design_counts.get(d, 0) + 1
    for m in s.get("statistical_methods", []):
      stat_counts[m] = stat_counts.get(m, 0) + 1

  tax_rows = [["Category", "Method / Design ID", "Standardized Name", "Emergence Era", "Tracked Studies Count", "Description", "Common Tools & Software", "Detection Keywords"]]
  for item in taxonomy["research_designs"]:
    tax_rows.append([
        item["category"],
        item["id"],
        item["name"],
        item["emergence_era"],
        str(design_counts.get(item["name"], 0)),
        item["description"],
        item["common_tools"],
        ", ".join(item["keywords"]),
    ])
  for item in taxonomy["statistical_methods"]:
    tax_rows.append([
        item["category"],
        item["id"],
        item["name"],
        item["emergence_era"],
        str(stat_counts.get(item["name"], 0)),
        item["description"],
        item["common_tools"],
        ", ".join(item["keywords"]),
    ])

  # 4. Weekly_Logs rows
  log_rows = [["Run Date", "ISO Week", "Window Checked", "Sources Queried", "Papers Scanned", "Papers Added", "Novel Methods Flagged", "Weekly Highlights"]]
  for lg in logs:
    log_rows.append([
        lg["run_date"],
        lg["iso_week"],
        lg["window_checked"],
        lg["sources_queried"],
        str(lg["papers_scanned"]),
        str(lg["papers_added"]),
        str(lg["novel_methods_flagged"]),
        lg["highlights"],
    ])

  batch_ops = [
      {"op": "write", "range": "Studies!A1", "data": studies_rows},
      {"op": "write", "range": "Method_Trends!A1", "data": trends_rows},
      {"op": "write", "range": "Methods_Taxonomy!A1", "data": tax_rows},
      {"op": "write", "range": "Weekly_Logs!A1", "data": log_rows},
  ]

  batch_path = Path("/tmp/psych_db_sheets_batch.json")
  batch_path.write_text(json.dumps(batch_ops, indent=2), encoding="utf-8")

  if "--sync-sheets" in sys.argv:
    cmd = ["gsheets", "mutate", "batch", SPREADSHEET_ID, "-f", str(batch_path)]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
  else:
    print(f"Prepared CSV ({len(studies)} studies) and batch file at {batch_path}")


if __name__ == "__main__":
  main()
