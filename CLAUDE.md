# DayOne: The Dallas Clearance Project

Course project (ITSS/OPRE 3312). The product is a Streamlit dashboard, `src/app.py`, that reads `reports/` and imports its arithmetic from `src/`. The same Streamlit server also hosts a plain HTML version of the site.

## Running the dashboard and the website

Always do these steps in order. Skipping one is how people end up seeing the old version.

1. Be on the right branch. Until the pull request is merged, the current design is only on `feature/wk14-option-c`; `main` still has the old dark dashboard.
   ```bash
   git fetch && git checkout feature/wk14-option-c && git pull
   ```
2. Stop any Streamlit that is already running. An old server keeps serving the old app, and Streamlit reads `.streamlit/config.toml` (which turns on the website) only when it starts. Find it with `lsof -i :8501` (Windows: `netstat -ano | findstr 8501`) and stop it, or press Ctrl+C in its terminal.
3. Install and start from the repo root, never from inside `src/`:
   ```bash
   pip install -r requirements.txt
   streamlit run src/app.py
   ```
4. Open:
   - Dashboard: http://localhost:8501
   - Website: http://localhost:8501/app/static/site/index.html (or the "Website version" button at the top of the dashboard)

If Streamlit says port 8501 is in use and starts on 8502, step 2 was skipped: an old server is still on 8501. Stop it and start again.

## What the current version looks like

A slanted Dallas night-skyline photo behind the headline "Nine in ten Dallas homicides were solved between 1965 and 1974. Since 2014, 54%.", a white card with the clearance rate, a year-range filter bar, and tabs: Series, Map, What-If, Model, Sources & Method. A dark page with a sidebar is the old version. A yellow "website link is off" message means step 2 or 3 was skipped.

## Do not

- Do not open `site/index.html`. That folder is an old build and is not used any more. The website is built automatically into `src/static/site/` when the app starts (`src/build_site.py`); `python -m src.build_site` rebuilds it by hand.
- Do not start a second web server (`python -m http.server`) for the website. Streamlit serves it.

## Code layout

- `src/app.py`: the dashboard. Computes nothing itself (course rule): numbers come from `src/clearance.py`, files from `reports/`.
- `src/app.css`, `.streamlit/config.toml`: the dashboard's look. `src/static/`: the skyline photo, served by Streamlit.
- `src/build_site.py`, `src/web/`: the HTML website (templates, CSS, the year-filter script).
- Tests: `pytest` from the repo root.
