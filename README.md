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

## Website version (hosted by the same Streamlit app)

The same findings as a plain HTML site, with its own year filter and a Sources page. Streamlit serves it from `src/static/` (`enableStaticServing` in `.streamlit/config.toml`), so it needs no second server:

```bash
streamlit run src/app.py           # dashboard:  http://localhost:8501
                                   # website:    http://localhost:8501/app/static/site/index.html
```

The dashboard's "Website version" button and the website's "Dashboard" link switch between the two. The app builds the website itself when it starts (`src/build_site.py`, into `src/static/site/`, which is not committed), so after a `git pull` on the server `sudo systemctl restart clearance` updates both. To build it by hand: `python -m src.build_site`. On the Linode server, add this line under `[Service]` in `clearance.service` so the website exists even before anyone opens the dashboard:

```ini
ExecStartPre=/home/squad/app/.venv/bin/python -m src.build_site
``` The map is copied from `reports/dallas_map.html`, so rebuild after changing the map. Templates: `src/web/templates/`; styles and script: `src/web/assets/`.

## Data sources

- Murder Accountability Project, UCR homicide and clearance data (UCR65_25), murderdata.org, accessed 2026-11-11.
- The Washington Post, Unsolved Homicide Database, github.com/washingtonpost/data-homicides, 2018. CC BY-NC-SA 4.0. Victim names are dropped on load; aggregate analysis only.
