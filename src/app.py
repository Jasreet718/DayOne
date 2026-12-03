# src/app.py — Week 14: Operation Localhost
# The dashboard. It computes nothing new: every tab reads a file an earlier week produced.
# Run from the repo root:  streamlit run src/app.py   -> opens http://localhost:8501
# The look (colours, fonts) lives in .streamlit/config.toml, not in this file.
#
# Needs only reports/ (committed), so it runs on a fresh clone without data/ or case.db.

import streamlit as st
import pandas as pd
# altair draws the Series chart. It comes with streamlit — nothing extra to install.
import altair as alt
# components.html drops a whole HTML page (week 10's folium map) into the app.
import streamlit.components.v1 as components
from pathlib import Path

# Browser tab title and full-width layout. This must be the first st. call.
st.set_page_config(page_title="The Dallas Clearance Project", page_icon="🗂️", layout="wide")


# Streamlit reruns this whole script every time a slider moves. @st.cache_data
# remembers what the function returned, so the CSV is read once, not on every move.
@st.cache_data
def load_series() -> pd.DataFrame:
    """Week 9's series: year, reported, cleared, clearance."""
    return pd.read_csv("reports/dallas_series.csv")


s = load_series()

# The case-file header. unsafe_allow_html lets st.markdown draw our own small bit of HTML:
# a red stamp, the title, and a one-line brief. The fonts come from config.toml.
st.markdown("""
<div style="border:1px solid #2C3644; border-left:6px solid #E3A13B; padding:18px 24px;
            background:#1B222D; border-radius:4px; margin-bottom:8px;">
  <span style="float:right; color:#D9534F; border:2px solid #D9534F; padding:2px 10px;
               font-family:'Special Elite'; letter-spacing:2px; transform:rotate(-4deg);
               display:inline-block;">UNSOLVED</span>
  <div style="font-family:'IBM Plex Mono'; color:#9AA3AF; font-size:13px; letter-spacing:1px;">
    CASE FILE · DALLAS POLICE DEPARTMENT · 1965–2025</div>
  <h1 style="margin:4px 0 6px 0;">The Dallas Clearance Project</h1>
  <div style="color:#C9C3B6;">Sixty years of Dallas homicides, how many were solved,
    and where the official numbers stop agreeing with each other.</div>
</div>
""", unsafe_allow_html=True)

# The headline numbers (slide 12 stretch). st.columns(4) makes four side-by-side boxes.
# Every number is worked out from the series file, not typed in.
unsolved = int((s.reported - s.cleared).sum())
# idxmax / idxmin give the ROW of the highest / lowest clearance; .loc reads that row.
best = s.loc[s.clearance.idxmax()]
worst = s.loc[s.clearance.idxmin()]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Homicides reported", f"{int(s.reported.sum()):,}", border=True)
k2.metric("Never cleared", f"{unsolved:,}", border=True)
k3.metric("Best year", f"{int(best.year)}", f"{best.clearance:.0%} cleared", border=True)
# delta_color="inverse" shows the worst year's figure in red instead of green.
k4.metric("Worst year", f"{int(worst.year)}", f"{worst.clearance:.0%} cleared",
          delta_color="inverse", border=True)

# st.tabs makes the four tabs; each "with" block below fills one of them.
tab_series, tab_map, tab_whatif, tab_model = st.tabs(
    ["📈 Series", "🗺️ Map", "⚖️ What-If", "🧠 Model"])

with tab_series:
    # The first and last year in the file, as plain ints for the slider.
    lo, hi = int(s.year.min()), int(s.year.max())
    # A slider with a (start, end) default gives back a pair: the range the user picked.
    years = st.slider("Years", lo, hi, (lo, hi))
    # between(*years) unpacks the pair: between(1965, 2025). .copy() so we can add a column.
    view = s[s.year.between(*years)].copy()
    # 0.47 -> 47, the same scaling as week 10's chart.
    view["clearance_pct"] = view.clearance * 100

    # The line. scale=alt.Scale(domain=[0, 100]) locks the y-axis at 0–100% — week 10's
    # honesty rule. (st.line_chart would zoom the axis in and make dips look bigger.)
    line = alt.Chart(view).mark_line(point=True, color="#E3A13B").encode(
        x=alt.X("year:Q", title="Year", axis=alt.Axis(format="d")),
        y=alt.Y("clearance_pct:Q", title="Clearance (%) — FBI definition",
                scale=alt.Scale(domain=[0, 100])),
        tooltip=["year", "reported", "cleared", alt.Tooltip("clearance_pct", format=".1f")],
    )
    # Week 10's suspicious year, marked in red — but only if it's inside the chosen range.
    flag = view[view.year == 2017]
    mark = alt.Chart(flag).mark_point(size=160, color="#D9534F", filled=True).encode(
        x="year:Q", y="clearance_pct:Q")
    label = alt.Chart(flag).mark_text(align="right", dx=-10, dy=-12, color="#D9534F",
                                      font="Special Elite").encode(
        x="year:Q", y="clearance_pct:Q", text=alt.value("2017: reporting change?"))
    # + layers the three charts on top of each other.
    st.altair_chart(line + mark + label, width="stretch")

    st.markdown("**Suspicious year:** 2017 — clearance jumps to 80% in one year, then falls to "
                "40% in 2018. Consistent with a reporting change, not a policing change. "
                "2025 is a partial year.")
    # Open data, literally (slide 12 stretch): hand the visitor the exact CSV.
    st.download_button("⬇ Download the series (CSV)", s.to_csv(index=False),
                       "dallas_series.csv", "text/csv")

with tab_map:
    # Read week 10's map file as text and embed it. Nothing about the map is rebuilt here.
    html = Path("reports/dallas_map.html").read_text(encoding="utf-8")
    components.html(html, height=600, scrolling=False)
    st.caption("1,567 Dallas homicides, 2007–2017. Orange = open / no arrest. "
               "Source: Washington Post.")

with tab_whatif:
    st.header("What if Dallas had held a different clearance rate?")
    # Two columns: the dial on the left (wider), the answer on the right.
    left, right = st.columns([2, 1])
    with left:
        # 30 to 90, starting at 62.
        base = st.slider("Counterfactual clearance %", 30, 90, 62)
    cf = s.copy()
    # Cases that WOULD have been cleared each year at the slider's rate.
    cf["cf_cleared"] = cf.reported * base / 100
    # How many more than actually were. .clip(lower=0) turns negatives into 0, so years
    # that beat the slider's rate don't cancel out years that fell short.
    extra = (cf.cf_cleared - cf.cleared).clip(lower=0)
    with right:
        # :, adds thousands commas, like week 2's f-string formatting.
        st.metric("Additional cases cleared, 1965–2025", f"{int(extra.sum()):,}", border=True)
    # The honesty caption. Non-negotiable (slide 5): a model, a dial, outcomes not effort.
    st.caption("A model, not a promise. Assumes the clearance rate is a dial and nothing else "
               "changes. It says what outcomes would have been if rates had matched, not that "
               "anyone tried less hard.")

with tab_model:
    # Week 13's tree importances. index_col=0 makes the feature names the labels;
    # .squeeze() turns the one-column table into a Series that bar_chart can draw.
    imp = pd.read_csv("reports/feature_importances.csv", index_col=0).squeeze()
    st.subheader("What the tree model leaned on")
    # Only the features the tree actually used — the rest are 0 and would be empty bars.
    # horizontal=True puts the long feature names down the side where they fit.
    st.bar_chart(imp[imp > 0], horizontal=True, color="#E3A13B")
    # Week 13's notes, including the three careful sentences, shown as written.
    st.markdown(Path("reports/model_notes.md").read_text(encoding="utf-8"))

# Footer: where every number came from.
st.divider()
st.caption("Sources: FBI UCR via Murder Accountability Project (murderdata.org) · Washington Post "
           "Unsolved Homicide Database · City of Dallas OpenData. Aggregate analysis only.")
