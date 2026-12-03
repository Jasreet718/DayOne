# src/app.py — Week 14: Operation Localhost
# The dashboard. It computes nothing new: every panel reads a file an earlier week produced.
# Run from the repo root:  streamlit run src/app.py   -> opens http://localhost:8501
# The look (colours, fonts) lives in .streamlit/config.toml, not in this file.
#
# Needs only reports/ (committed), so it runs on a fresh clone without data/ or case.db.

import streamlit as st
import pandas as pd
# altair draws the custom charts. It comes with streamlit — nothing extra to install.
import altair as alt
# components.html drops a whole HTML page (week 10's folium map) into the app.
import streamlit.components.v1 as components
import sys
from pathlib import Path

# `streamlit run src/app.py` puts src/ on the import path, not the repo root, so
# "from src.casemap import ..." would fail. This adds the repo root (handout section 3).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.casemap import build_map, WAPO, CITY   # week 10's map builder, imported not copied

AMBER, SLATE, RED = "#E3A13B", "#5B6B82", "#E5534B"

# Browser tab title and full-width layout. This must be the first st. call.
st.set_page_config(page_title="The Dallas Clearance Project", layout="wide")

# A little CSS for the dashboard feel: tighter top padding, small uppercase card labels.
st.markdown("""
<style>
.block-container {padding-top: 2rem;}
[data-testid="stMetricLabel"] p {text-transform: uppercase; letter-spacing: .06em;
                                 font-size: .75rem; color: #9AA3AF;}
.panel-title {font-weight: 600; font-size: 1rem; margin: 0;}
.panel-sub {color: #9AA3AF; font-size: .8rem; margin: 0 0 .5rem 0;}
</style>
""", unsafe_allow_html=True)


# Streamlit reruns this whole script every time a slider moves. @st.cache_data
# remembers what the function returned, so each file is read once, not on every move.
@st.cache_data
def load_series() -> pd.DataFrame:
    """Week 9's series: year, reported, cleared, clearance."""
    return pd.read_csv("reports/dallas_series.csv")


@st.cache_data
def load_points() -> pd.DataFrame:
    """Week 10's map points: source, year, lat, lon, unsolved. Written by src.casemap."""
    return pd.read_csv("reports/map_points.csv")


# Building 1,500 dots takes a second, so remember each map by its (source, years) choice.
@st.cache_data
def map_html(source: str, y0: int, y1: int) -> str:
    """The folium map for one source and year range, as a full HTML page."""
    pts = load_points()
    shown = pts[(pts.source == source) & pts.year.between(y0, y1)]
    return build_map(shown, f"{source} &middot; showing {y0}&ndash;{y1}").get_root().render()


@st.cache_data
def load_importances() -> pd.Series:
    """Week 13's tree importances, feature name -> importance."""
    return pd.read_csv("reports/feature_importances.csv", index_col=0).squeeze()


def panel_title(title: str, sub: str) -> None:
    """The bold title + grey subtitle at the top of every card."""
    st.markdown(f'<p class="panel-title">{title}</p><p class="panel-sub">{sub}</p>',
                unsafe_allow_html=True)


s = load_series()
lo, hi = int(s.year.min()), int(s.year.max())

# ---- Sidebar: the controls live here, like any dashboard ----
with st.sidebar:
    st.markdown("### Dallas Clearance Project")
    st.caption("Homicide clearance audit · Dallas Police Department")
    st.divider()
    st.markdown("**Filters**")
    # One year range for the whole dashboard: cards, Series and What-If all follow it.
    years = st.slider("Year range", lo, hi, (lo, hi))
    st.divider()
    st.markdown("**Data**")
    # Open data, literally (slide 12 stretch): hand the visitor the exact CSV.
    st.download_button("Download series (CSV)", s.to_csv(index=False),
                       "dallas_series.csv", "text/csv", width="stretch")
    st.caption("Cleared = FBI definition: arrest or exceptional means. 2025 is a partial year.")
    st.divider()
    st.caption("Sources: FBI UCR via Murder Accountability Project · Washington Post Unsolved "
               "Homicide Database · City of Dallas OpenData. Aggregate analysis only.")

# between(*years) unpacks the pair: between(1965, 2025). .copy() so we can add columns.
view = s[s.year.between(*years)].copy()
view["clearance_pct"] = view.clearance * 100
view["unsolved"] = view.reported - view.cleared

# ---- Header ----
st.markdown("## The Dallas Clearance Project")
st.caption(f"Showing {years[0]}–{years[1]} · {len(view)} years · "
           "FBI UCR via Murder Accountability Project")

# ---- KPI cards: four numbers, each with a sparkline of its year-by-year values ----
reported, cleared = int(view.reported.sum()), int(view.cleared.sum())
# The delta compares the last year in range with the first, in percentage points.
change = view.clearance_pct.iloc[-1] - view.clearance_pct.iloc[0]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Homicides reported", f"{reported:,}", border=True,
          chart_data=view.reported, chart_type="bar")
k2.metric("Cleared", f"{cleared:,}", border=True,
          chart_data=view.cleared, chart_type="bar")
k3.metric("Clearance rate", f"{cleared / reported:.1%}", f"{change:+.1f} pts over range",
          border=True, chart_data=view.clearance_pct, chart_type="line")
k4.metric("Never cleared", f"{int(view.unsolved.sum()):,}", border=True,
          chart_data=view.unsolved, chart_type="area")

# st.tabs makes the four tabs the slides ask for; each "with" block fills one.
tab_series, tab_map, tab_whatif, tab_model = st.tabs(["Series", "Map", "What-If", "Model"])

with tab_series:
    left, right = st.columns([2, 1])
    with left:
        with st.container(border=True):
            panel_title("Clearance rate by year", "Share of reported homicides cleared, 0–100%")
            # scale=alt.Scale(domain=[0, 100]) locks the y-axis at 0–100% — week 10's honesty
            # rule. (st.line_chart would zoom the axis in and make dips look bigger.)
            line = alt.Chart(view).mark_line(point=True, color=AMBER).encode(
                x=alt.X("year:Q", title=None, axis=alt.Axis(format="d")),
                y=alt.Y("clearance_pct:Q", title="Clearance (%)", scale=alt.Scale(domain=[0, 100])),
                tooltip=["year", "reported", "cleared",
                         alt.Tooltip("clearance_pct", title="clearance %", format=".1f")],
            )
            # Week 10's suspicious year, marked in red — only if it's inside the chosen range.
            flag = view[view.year == 2017]
            mark = alt.Chart(flag).mark_point(size=140, color=RED, filled=True).encode(
                x="year:Q", y="clearance_pct:Q")
            label = alt.Chart(flag).mark_text(align="right", dx=-10, dy=-12, color=RED).encode(
                x="year:Q", y="clearance_pct:Q", text=alt.value("2017: reporting change?"))
            # + layers the three charts on top of each other.
            st.altair_chart(line + mark + label, width="stretch")
    with right:
        with st.container(border=True):
            panel_title("Biggest year-over-year swings", "Week 9 sanity check 3, in this range")
            # Same check as week 9: change from the year before, biggest moves first.
            swings = view[["year", "clearance_pct"]].copy()
            swings["change"] = swings.clearance_pct.diff()
            swings = swings.dropna().reindex(swings.change.abs().sort_values(ascending=False).index)
            st.dataframe(swings.head(6), hide_index=True, width="stretch",
                         column_config={
                             "year": st.column_config.NumberColumn("Year", format="%d"),
                             "clearance_pct": st.column_config.NumberColumn("Clearance", format="%.1f%%"),
                             "change": st.column_config.NumberColumn("Change", format="%+.1f pts"),
                         })
            st.caption("2017 up 30 points, then 2018 down 40: consistent with a reporting "
                       "change, not a policing change.")

    with st.container(border=True):
        panel_title("Reported vs cleared", "Homicides per year; the gap between them is the unsolved pile")
        # melt turns two columns (reported, cleared) into rows tagged by name, so altair
        # can draw them as two coloured layers from one table.
        long = view.melt(id_vars="year", value_vars=["reported", "cleared"],
                         var_name="count", value_name="homicides")
        bars = alt.Chart(long).mark_area(opacity=0.55, line=True).encode(
            x=alt.X("year:Q", title=None, axis=alt.Axis(format="d")),
            y=alt.Y("homicides:Q", title="Homicides", stack=None),
            color=alt.Color("count:N", scale=alt.Scale(domain=["reported", "cleared"],
                                                        range=[SLATE, AMBER]),
                            legend=alt.Legend(orient="top", title=None)),
            tooltip=["year", "count", "homicides"],
        )
        st.altair_chart(bars, width="stretch")

with tab_map:
    pts = load_points()
    # Two sources cover different years, so the visitor picks one. required=True means
    # one is always selected (clicking the active one again won't clear it).
    source = st.segmented_control("Source", [WAPO, CITY], default=WAPO, required=True)
    # The sidebar's year range filters the dots, like every other panel.
    shown = pts[(pts.source == source) & pts.year.between(*years)]

    if shown.empty:
        st.info(f"No cases from {source} in {years[0]}–{years[1]}. "
                "Move the sidebar's year range into the years this source covers.")
    else:
        # Three numbers for exactly the dots on the map.
        m1, m2, m3 = st.columns(3)
        m1.metric("Cases on the map", f"{len(shown):,}", border=True)
        m2.metric("Open / no arrest", f"{int(shown.unsolved.sum()):,}", border=True)
        m3.metric("Share unsolved", f"{shown.unsolved.mean():.0%}", border=True)
        with st.container(border=True):
            # The range actually covered, which can be narrower than the sidebar's.
            y0, y1 = int(shown.year.min()), int(shown.year.max())
            panel_title(f"Where cases went unsolved, {y0}–{y1}",
                        "Orange = open / no arrest · green = closed · switch the background top-right")
            components.html(map_html(source, *years), height=620, scrolling=False)
    st.caption("Unsolved: the Post's 'Open/No arrest', or the city's 'Open' or 'Suspended' status. "
               "The two sources count cases differently; see week 11's audit.")

with tab_whatif:
    left, right = st.columns([2, 1])
    with left:
        with st.container(border=True):
            panel_title("What if Dallas had held a different clearance rate?",
                        f"Applied to every year in {years[0]}–{years[1]}")
            # 30 to 90, starting at 62.
            base = st.slider("Counterfactual clearance %", 30, 90, 62)
    cf = view.copy()
    # Cases that WOULD have been cleared each year at the slider's rate.
    cf["cf_cleared"] = cf.reported * base / 100
    # How many more than actually were. .clip(lower=0) turns negatives into 0, so years
    # that beat the slider's rate don't cancel out years that fell short.
    cf["extra"] = (cf.cf_cleared - cf.cleared).clip(lower=0)
    with right:
        st.metric(f"Additional cases cleared, {years[0]}–{years[1]}",
                  f"{int(cf.extra.sum()):,}", border=True)
    with st.container(border=True):
        panel_title("Additional cases by year", "Years already above the dial add nothing")
        st.bar_chart(cf, x="year", y="extra", color=AMBER, x_label="", y_label="Additional cases")
        # The honesty caption. Non-negotiable (slide 5): a model, a dial, outcomes not effort.
        st.caption("A model, not a promise. Assumes the clearance rate is a dial and nothing else "
                   "changes. It says what outcomes would have been if rates had matched, not that "
                   "anyone tried less hard.")

with tab_model:
    imp = load_importances()
    left, right = st.columns([1, 1])
    with left:
        with st.container(border=True):
            panel_title("What the tree model leaned on", "Week 13 · decision tree importances")
            # Only the features the tree actually used — the rest are 0 and would be empty bars.
            st.bar_chart(imp[imp > 0], horizontal=True, color=AMBER)
    with right:
        with st.container(border=True, height=520):
            # Week 13's notes, including the three careful sentences, shown as written.
            st.markdown(Path("reports/model_notes.md").read_text(encoding="utf-8"))
