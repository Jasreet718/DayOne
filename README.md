GitHub Username: Jasreet718
Repo Link: https://github.com/Jasreet718/DayOne.git
Team Name: DayOne
Team mates: Tanveer Mangat, Albin AbrahamMathew and Jotish Chowdary Boddu

git config --global user.name "Jasreet718"
git config --global user.email "jkm220000@utdallas.edu"
## Setup from zero

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m src.get_data             # downloads the raw data into data/ (gitignored)
python -m src.series               # writes reports/dallas_series.csv
pytest
```

## Dashboard

```bash
streamlit run src/app.py           # from the repo root -> http://localhost:8501
```

Five tabs: Series, Map, What-If, Model, Sources & Method, all driven by one year filter. The app reads only `reports/` and does its arithmetic through `src/clearance.py` (tested in `tests/test_clearance.py`). Theme: `.streamlit/config.toml`; layout: `src/app.css`; skyline photo: `src/static/` (Carol M. Highsmith, Library of Congress, public domain).

## Static website (optional)

The same findings as a plain HTML site, with its own year filter and a Sources page:

```bash
python -m src.build_site           # writes site/ from the files in reports/ (site/ is not committed)
python -m http.server -d site 8000 # then open http://localhost:8000
```

Templates: `src/web/templates/`; styles and script: `src/web/assets/`. The map is copied from `reports/dallas_map.html`, so rebuild after changing the map.

## Data sources

- Murder Accountability Project, UCR homicide and clearance data (UCR65_25), murderdata.org, accessed 2026-11-11.
- The Washington Post, Unsolved Homicide Database, github.com/washingtonpost/data-homicides, 2018. CC BY-NC-SA 4.0. Victim names are dropped on load; aggregate analysis only.
