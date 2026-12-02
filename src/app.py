# src/app.py — Week 14: Operation Localhost
# The dashboard. It computes nothing new: every tab reads a file an earlier week produced.
# Run from the repo root:  streamlit run src/app.py   -> opens http://localhost:8501
#
# Needs only reports/ (committed), so it runs on a fresh clone without data/ or case.db.

import streamlit as st
import pandas as pd
# components.html drops a whole HTML page (week 10's folium map) into the app.
import streamlit.components.v1 as components
from pathlib import Path

# Browser tab title and full-width layout. This must be the first st. call.
st.set_page_config(page_title="The Dallas Clearance Project", layout="wide")
# The app name goes here — the squad picks it, and it goes on a real URL next week.
st.title("The Dallas Clearance Project")
st.caption("ITSS/OPRE 3312 · Sources: FBI UCR via Murder Accountability Project; "
           "Washington Post Unsolved Homicide Database; City of Dallas OpenData")


# Streamlit reruns this whole script every time a slider moves. @st.cache_data
# remembers what the function returned, so the CSV is read once, not on every move.
@st.cache_data
def load_series() -> pd.DataFrame:
    """Week 9's series: year, reported, cleared, clearance."""
    return pd.read_csv("reports/dallas_series.csv")


s = load_series()
# st.tabs makes the four tabs; each "with" block below fills one of them.
tab_series, tab_map, tab_whatif, tab_model = st.tabs(["Series", "Map", "What-If", "Model"])

with tab_series:
    # The first and last year in the file, as plain ints for the slider.
    lo, hi = int(s.year.min()), int(s.year.max())
    # A slider with a (start, end) default gives back a pair: the range the user picked.
    years = st.slider("Years", lo, hi, (lo, hi))
    # between(*years) unpacks the pair: between(1965, 2025). .copy() so we can add a column.
    view = s[s.year.between(*years)].copy()
    # 0.47 -> 47, the same scaling as week 10's chart.
    view["clearance_pct"] = view.clearance * 100
    st.line_chart(view, x="year", y="clearance_pct", y_label="Clearance (%) — FBI definition")
    # Week 10's annotated year, in words — the line chart can't draw an arrow.
    st.markdown("**Suspicious year:** 2017 — clearance jumps to 80% in one year, then falls to "
                "40% in 2018. Consistent with a reporting change, not a policing change. "
                "2025 is a partial year.")

with tab_map:
    # Read week 10's map file as text and embed it. Nothing about the map is rebuilt here.
    html = Path("reports/dallas_map.html").read_text(encoding="utf-8")
    components.html(html, height=600, scrolling=False)
    st.caption("1,567 Dallas homicides, 2007–2017. Orange = open / no arrest. "
               "Source: Washington Post.")

with tab_whatif:
    st.header("What if Dallas had held a different clearance rate?")
    # 30 to 90, starting at 62.
    base = st.slider("Counterfactual clearance %", 30, 90, 62)
    cf = s.copy()
    # Cases that WOULD have been cleared each year at the slider's rate.
    cf["cf_cleared"] = cf.reported * base / 100
    # How many more than actually were. .clip(lower=0) turns negatives into 0, so years
    # that beat the slider's rate don't cancel out years that fell short.
    extra = (cf.cf_cleared - cf.cleared).clip(lower=0)
    # :, adds thousands commas, like week 2's f-string formatting.
    st.metric("Additional cases that would have been cleared, 1965–2025", f"{int(extra.sum()):,}")
    # The honesty caption. Non-negotiable (slide 5): a model, a dial, outcomes not effort.
    st.caption("A model, not a promise. Assumes the clearance rate is a dial and nothing else "
               "changes. It says what outcomes would have been if rates had matched, not that "
               "anyone tried less hard.")

with tab_model:
    # Week 13's tree importances. index_col=0 makes the feature names the labels;
    # .squeeze() turns the one-column table into a Series that bar_chart can draw.
    imp = pd.read_csv("reports/feature_importances.csv", index_col=0).squeeze()
    # Only the features the tree actually used — the rest are 0 and would be empty bars.
    st.bar_chart(imp[imp > 0])
    # Week 13's notes, including the three careful sentences, shown as written.
    st.markdown(Path("reports/model_notes.md").read_text(encoding="utf-8"))
