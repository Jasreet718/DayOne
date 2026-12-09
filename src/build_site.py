# src/build_site.py — the public website (Option C).
# Like the dashboard, it computes nothing new: every number is read from a file in reports/.
# Run from the repo root:  python -m src.build_site   -> writes src/static/site/
# Streamlit then hosts it next to the dashboard (enableStaticServing in .streamlit/config.toml):
#   streamlit run src/app.py   -> http://localhost:8501/app/static/site/index.html
#
# The page is rendered here with the full range's numbers. assets/site.js then draws the
# charts and redraws everything when the year filter or the What-If dial moves.

import json
import re
import shutil
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

# Paths from this file, not from the folder Streamlit was started in.
ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
WEB = ROOT / "src" / "web"
OUT = ROOT / "src" / "static" / "site"
# From /app/static/site/ three levels up is the Streamlit app's root: the dashboard.
DASHBOARD_URL = "../../../"

EARLY = (1965, 1974)      # "then" in the headline
LATE_FROM = 2014          # "now" in the headline


# ---------- loading ----------

def load_series() -> pd.DataFrame:
    """Week 9's series plus the derived columns every page uses."""
    s = pd.read_csv(REPORTS / "dallas_series.csv")
    s["pct"] = s.clearance * 100
    s["unsolved"] = s.reported - s.cleared
    return s


def load_importances() -> pd.Series:
    """Week 13's tree importances; only the features the tree used."""
    imp = pd.read_csv(REPORTS / "feature_importances.csv", index_col=0).squeeze()
    return imp[imp > 0].sort_values(ascending=False)


def load_scores() -> list[tuple[str, float]]:
    """The test-accuracy table in week 13's model notes, as (model, score) rows."""
    text = (REPORTS / "model_notes.md").read_text(encoding="utf-8")
    return [(m, float(v)) for m, v in re.findall(r"^\| (.+?) \| (0\.\d+) \|$", text, re.M)]


def rate(s: pd.DataFrame, lo: int, hi: int) -> float:
    """Pooled clearance rate over a year range: total cleared / total reported."""
    v = s[s.year.between(lo, hi)]
    return v.cleared.sum() / v.reported.sum()


# ---------- pages ----------

FRACTION_WORDS = {10: "Ten in ten", 9: "Nine in ten", 8: "Eight in ten", 7: "Seven in ten",
                  6: "Six in ten", 5: "Half of", 4: "Four in ten", 3: "Three in ten"}


def context() -> dict:
    s = load_series()
    y0, y1 = int(s.year.min()), int(s.year.max())
    reported, cleared = int(s.reported.sum()), int(s.cleared.sum())
    early, late = rate(s, *EARLY), rate(s, LATE_FROM, y1)

    swings = s[["year", "pct"]].copy()
    swings["change"] = swings.pct.diff()
    swings = swings.dropna().reindex(swings.change.abs().sort_values(ascending=False).index)

    imp = load_importances()
    return {
        "y0": y0, "y1": y1, "years": len(s),
        "reported": reported, "cleared": cleared, "unsolved": reported - cleared,
        "rate": cleared / reported,
        "change": s.pct.iloc[-1] - s.pct.iloc[0],
        "early": early, "late": late, "early_range": EARLY, "late_from": LATE_FROM,
        "early_words": FRACTION_WORDS.get(round(early * 10), f"{early:.0%} of"),
        "swings": swings.head(6).itertuples(),
        # Quick buttons on the year filter: (label, from, to).
        "presets": [("All years", y0, y1), (f"{EARLY[0]}–{EARLY[1]}", *EARLY),
                    (f"Since {LATE_FROM}", LATE_FROM, y1)],
        "importances": [(name, v, v / imp.max()) for name, v in imp.items()],
        "scores": load_scores(),
        # The year filter, charts and What-If redraw in the browser from these rows (assets/site.js).
        "dashboard_url": DASHBOARD_URL,
        "series_json": Markup(json.dumps(
            s[["year", "reported", "cleared"]].to_dict(orient="records"))),
    }


def build(out: Path = OUT) -> Path:
    env = Environment(loader=FileSystemLoader(WEB / "templates"),
                      autoescape=select_autoescape(["html"]))
    out.mkdir(parents=True, exist_ok=True)
    ctx = context()
    for page in ("index.html", "sources.html"):
        (out / page).write_text(env.get_template(page).render(**ctx, page=page),
                                encoding="utf-8")
    # Static files: stylesheet, photo, week 10's map, and the CSV the download button hands out.
    shutil.copytree(WEB / "assets", out / "assets", dirs_exist_ok=True)
    shutil.copy(REPORTS / "dallas_map.html", out / "map.html")
    shutil.copy(REPORTS / "dallas_series.csv", out / "dallas_series.csv")
    return out


if __name__ == "__main__":
    print("wrote", build().resolve() / "index.html")
