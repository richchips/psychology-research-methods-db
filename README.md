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
│   ├── method_trends.json      # 51-year (1975–2026) hasabstract-normalized PubMed adoption curves
│   ├── method_trends.csv       # Flat CSV export of longitudinal trends
│   ├── methods_taxonomy.json   # Standardized 11 designs & 12 statistical method families
│   ├── sources_config.json     # Full tracked journal, preprint & OpenAlex source roster
│   └── weekly_logs.json        # Audit log of weekly automated checks
├── docs/
│   └── index.html              # Self-contained interactive visual timeline & database explorer
├── scripts/
│   ├── pubmed_api.py           # Rate-limited NCBI PubMed E-utilities wrapper
│   ├── europepmc_api.py        # Rate-limited Europe PMC Open Access wrapper
│   ├── openalex_cli.py         # OpenAlex wrapper (uses OPENALEX_API_KEY when set)
│   ├── collect_trends.py       # Refreshes 1975–2026 PubMed adoption baselines
│   ├── sync_database.py        # Exports CSVs and syncs all 4 tabs to Google Sheets
│   ├── build_dashboard.py      # Rebuilds docs/index.html from data/*.json
│   └── dashboard_template.html # Standalone HTML/CSS/JS template for docs/index.html
└── .licenses/                  # Source database terms & licensing records
```

## Tracked Sources (`data/sources_config.json`)

- **Quantitative, Psychometrics & Meta-Science (PubMed):** *Psychological Methods*, *Behavior Research Methods*, *Multivariate Behavioral Research*, *Psychometrika*, *AMPPS*, *British Journal of Mathematical and Statistical Psychology*, *Assessment*, *Perspectives on Psychological Science*
- **Flagship & General (PubMed):** *Psychological Science*, *Nature Human Behaviour*, *Psychological Bulletin*, *Annual Review of Psychology*, *Royal Society Open Science* (psychology-filtered)
- **Cognitive & Experimental (PubMed):** *Journal of Experimental Psychology: General*, *Psychonomic Bulletin & Review*, *Cognition*, *Cognitive Psychology*, *Trends in Cognitive Sciences*
- **Social, Clinical, Developmental & Applied (PubMed):** *Journal of Personality and Social Psychology*, *Clinical Psychological Science*, *Journal of Psychopathology and Clinical Science*, *Journal of Consulting and Clinical Psychology*, *Developmental Psychology*, *Child Development*, *Journal of Applied Psychology*
- **Preprints:** Europe PMC (`SRC:PPR`) & arXiv (`stat.ME`, `stat.AP`)
- **OpenAlex (active automatically when `OPENALEX_API_KEY` is configured):** *Structural Equation Modeling*, *AMPPS* (full), *Organizational Research Methods*, *Journal of Mathematical Psychology*, *Qualitative Psychology*, *Social Psychological and Personality Science*, *European Journal of Personality*, *Nature Reviews Psychology*, *Collabra: Psychology*, *Meta-Psychology*, and **PsyArXiv**.

## Google Sheets Tabs

1. **`Studies`** — Individual tracked papers with standardized Research Design, Statistical Methods, Novel Method flag, New/Notable Techniques callout, Open Science practices, summary, DOI, and PubMed links.
2. **`Method_Trends`** — 1975–2026 `hasabstract`-normalized PubMed adoption rates (per 10,000 psychology papers + raw counts across 12 classical, core, and emerging method families) with an embedded trend line chart.
3. **`Methods_Taxonomy`** — Reference taxonomy of 11 research designs and 12 statistical method families with emergence eras, common software/packages, and live tracked counts.
4. **`Weekly_Logs`** — Chronological log of each Monday automated check.

## Refreshing Data Locally

```bash
# 1. Refresh 51-year (1975–2026) PubMed adoption baselines
uv run scripts/collect_trends.py

# 2. Export CSVs and sync all 4 tabs to Google Sheets
python3 scripts/sync_database.py --sync-sheets

# 3. Rebuild the standalone interactive visual timeline (docs/index.html)
python3 scripts/build_dashboard.py
```

## Data Sources & Licensing

- **NCBI PubMed** (E-utilities): Review terms at https://pubmed.ncbi.nlm.nih.gov/disclaimer/ and https://www.ncbi.nlm.nih.gov/home/about/policies/.
- **Europe PMC** (Open Access): Review terms at https://europepmc.org/.
- **OpenAlex**: Review terms at https://help.openalex.org/.
- Always verify the license of any individual article before reusing its full text.
