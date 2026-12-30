# Psychology Research Methods, Designs & Statistical Trends Database

An automated, continuously updated database and interactive visual timeline tracking **research designs**, **statistical & analytical methods**, and **newly introduced techniques/tools** across psychology and quantitative methodology journals.

## Quick Links

- **Live Google Sheets Database**: [Psychology Research Methods & Design Database](https://docs.google.com/spreadsheets/d/1MQXzTZECtr_bD0LX8Swu7WmxTKxeQVX5EJu6-PUcCrE/edit)
- **Interactive Visual Timeline**: [`docs/index.html`](docs/index.html) (enable GitHub Pages on `main` → `/docs` to browse directly on the web)
- **Weekly Schedule**: Every **Monday at 9:00 AM UK time (`Europe/London`)** via remote automation

## Repository Structure

```text
├── data/
│   ├── studies.json            # Canonical tracked studies database
│   ├── studies.csv             # Flat CSV export of tracked studies
│   ├── method_trends.json      # Biennial (2006–2026) empirical PubMed adoption curves
│   ├── method_trends.csv       # Flat CSV export of longitudinal trends
│   ├── methods_taxonomy.json   # Standardized 11 designs & 12 statistical method families
│   └── weekly_logs.json        # Audit log of weekly automated checks
├── docs/
│   └── index.html              # Self-contained interactive visual timeline & database explorer
├── scripts/
│   ├── pubmed_api.py           # Rate-limited NCBI PubMed E-utilities wrapper
│   ├── europepmc_api.py        # Rate-limited Europe PMC Open Access wrapper
│   ├── openalex_cli.py         # Optional OpenAlex wrapper (supports OPENALEX_API_KEY)
│   ├── collect_trends.py       # Refreshes 2006–2026 PubMed adoption baselines
│   ├── sync_database.py        # Exports CSVs and syncs all 4 tabs to Google Sheets
│   ├── build_dashboard.py      # Rebuilds docs/index.html from data/*.json
│   └── dashboard_template.html # Standalone HTML/CSS/JS template for docs/index.html
└── .licenses/                  # Source database terms & licensing records
```

## Tracked Journals

**Methodology & Quantitative Psychology Core:**
- *Psychological Methods*
- *Advances in Methods and Practices in Psychological Science (AMPPS)*
- *Behavior Research Methods*
- *Multivariate Behavioral Research*
- *Psychometrika*

**Broad Flagship Psychology:**
- *Psychological Science*
- *Nature Human Behaviour*
- *Journal of Personality and Social Psychology*
- *Clinical Psychological Science*
- *Journal of Experimental Psychology: General*
- *Psychological Bulletin*
- *Annual Review of Psychology*

## Google Sheets Tabs

1. **`Studies`** — Individual tracked papers with standardized Research Design, Statistical Methods, Novel Method flag, New/Notable Techniques callout, Open Science practices, summary, DOI, and PubMed links.
2. **`Method_Trends`** — 2006–2026 biennial PubMed adoption rates (per 10,000 psychology papers + raw counts) with an embedded trend line chart.
3. **`Methods_Taxonomy`** — Reference taxonomy of 11 research designs and 12 statistical method families with emergence eras, common software/packages, and live tracked counts.
4. **`Weekly_Logs`** — Chronological log of each Monday automated check.

## Refreshing Data Locally

```bash
# 1. Refresh 20-year PubMed adoption baselines (optional, e.g. quarterly/annually)
uv run scripts/collect_trends.py

# 2. Export CSVs and sync all 4 tabs to Google Sheets
python3 scripts/sync_database.py --sync-sheets

# 3. Rebuild the standalone interactive visual timeline (docs/index.html)
python3 scripts/build_dashboard.py
```

## Data Sources & Licensing

- **NCBI PubMed** (E-utilities): Review terms at https://pubmed.ncbi.nlm.nih.gov/disclaimer/ and https://www.ncbi.nlm.nih.gov/home/about/policies/.
- **Europe PMC** (Open Access): Review terms at https://europepmc.org/.
- **OpenAlex** (optional script): Review terms at https://help.openalex.org/.
- Always verify the license of any individual article before reusing its full text.
