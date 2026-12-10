# src/app.py — Week 14: Operation Localhost
# The dashboard. It computes nothing new: every panel reads a file an earlier week produced,
# and the arithmetic it shows lives in src/clearance.py (tested in tests/test_clearance.py).
# Run from the repo root:  streamlit run src/app.py   -> opens http://localhost:8501
# The look lives in .streamlit/config.toml (theme) and src/app.css (layout), not in this file.
# The skyline photo is served from src/static/ (enableStaticServing in config.toml).
#
# Needs only reports/ (committed), so it runs on a fresh clone without data/ or case.db.

import sys
from pathlib import Path

# Run from the repo root, `src` must be importable (week 14 supplement, section 3).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import altair as alt
import pandas as pd
import streamlit as st

from src.clearance import (GAP_PTS, SWING_PTS, audit_register, change_pts, city_vs_fbi,
                           load_series, pooled_rate, swings, unemployment_line, unemployment_years,
                           whatif_extra, window)
from src.build_site import build as build_website
from src.casemap import build_map, WAPO, CITY   # week 10's map builder, imported not copied

HERE = Path(__file__).parent
# Chart colours. They match the theme in .streamlit/config.toml.
INDIGO, REPORTED, AMBER, AMBER_TEXT, SOFT, LINE = (
    "#5145E5", "#AEB6D3", "#F5A524", "#9A5B00", "#4B5671", "#E6E9F2")
EARLY = (1965, 1974)      # "then" in the headline
LATE_FROM = 2014          # "now": the years the city's own feed covers
FLAG_YEAR = 2017          # week 10's suspicious year

# Browser tab title and full-width layout. This must be the first st. call.
st.set_page_config(page_title="The Dallas Clearance Project", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(f"<style>{(HERE / 'app.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)


# Streamlit reruns this whole script every time a slider moves. @st.cache_data
# remembers what the function returned, so each file is read once, not on every move.
@st.cache_data
def series() -> pd.DataFrame:
    """Week 9's series, with clearance_pct and unsolved added (src/clearance.py)."""
    return load_series()


@st.cache_resource
def website() -> str | None:
    """Build the HTML website into src/static/site/ once per server start, so the
    "Website version" button works on a laptop or on the Linode server.
    Returns None when the website is ready, or what to do when it can't be shown."""
    if not st.get_option("server.enableStaticServing"):
        # Streamlit reads .streamlit/config.toml only at start-up, and only from the
        # folder it was started in. Without it, /app/static/ answers 404.
        return ("The website link is off because Streamlit didn't load .streamlit/config.toml. "
                "Stop Streamlit (Ctrl+C), go to the repo root, and start it again: "
                "`streamlit run src/app.py`")
    try:
        build_website()
    except Exception as err:  # show the reason in the app instead of a dead link
        return f"The website could not be built: {err}. Try `python -m src.build_site` in a terminal."
    return None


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
def importances() -> pd.Series:
    """Week 13's tree importances, feature name -> importance."""
    return pd.read_csv("reports/feature_importances.csv", index_col=0).squeeze()


def styled(chart: alt.Chart, height: int = 300) -> alt.Chart:
    """One look for every chart: Inter, soft axis labels, light grid, no frame."""
    return (chart.properties(height=height)
            .configure(font="Inter")
            .configure_axis(labelColor=SOFT, titleColor=SOFT, gridColor=LINE, domainColor=LINE,
                            tickColor=LINE, labelFontSize=12, titleFontSize=12)
            .configure_legend(labelColor=SOFT, orient="top", title=None, labelFontSize=12)
            .configure_view(stroke=None))


def panel_title(title: str, sub: str) -> None:
    """The bold title + grey subtitle at the top of every card."""
    st.markdown(f'<p class="panel-title">{title}</p><p class="panel-sub">{sub}</p>',
                unsafe_allow_html=True)


def section_head(eyebrow: str, title: str, text: str) -> None:
    """The indigo eyebrow, big heading and grey paragraph that open each tab."""
    st.markdown(f'<div class="section-head"><p class="eyebrow-dark">{eyebrow}</p><h2>{title}</h2>'
                + (f"<p>{text}</p>" if text else "") + "</div>", unsafe_allow_html=True)


# The Sources & Method tab's content. Words only; every number in it was printed by a script.
SOURCES = [
    {"title": "UCR homicide and clearance data (UCR65_25)",
     "publisher": "Murder Accountability Project, from FBI Uniform Crime Reporting",
     "url": "https://www.murderdata.org", "link": "murderdata.org",
     "used": ["Hero and numbers", "Series", "What-If"],
     "rows": [("Coverage", "Dallas, 1965–2025. 2025 is a partial year."),
              ("What we take", "Homicides reported and cleared per year: 14,157 reported, 10,030 cleared."),
              ("Definition", "Cleared = FBI definition: arrest or exceptional means."),
              ("Accessed", "11 November 2026"),
              ("Project file", "<code>reports/dallas_series.csv</code>")]},
    {"title": "Unsolved Homicide Database", "publisher": "The Washington Post, 2018",
     "url": "https://github.com/washingtonpost/data-homicides", "link": "github.com/washingtonpost",
     "used": ["Map"],
     "rows": [("Coverage", "Dallas, 2007–2017: 1,567 homicides with location and case outcome."),
              ("What we take", "Coordinates and disposition. Orange dots on the map are cases still open with no arrest."),
              ("Privacy", "Victim names are dropped when the file is loaded. Aggregate analysis only."),
              ("License", "CC BY-NC-SA 4.0"),
              ("Project file", "<code>data/wapo_dallas.csv</code>")]},
    {"title": "Police Incidents (resource qv6i-rri7)", "publisher": "City of Dallas OpenData",
     "url": "https://www.dallasopendata.com/resource/qv6i-rri7.json", "link": "dallasopendata.com",
     "used": ["Map", "Model"],
     "rows": [("Coverage", "June 2014 to present: 1,118 murders after dropping 15 with no coordinates."),
              ("Definition", "Murder = <code>offincident</code> contains MURDER or equals HOMICIDE. "
                             "Unsolved = status is Open or Suspended."),
              ("What we take", "Service year, month, premise type, police division, latitude and longitude."),
              ("Fetched", "11 November 2026"),
              ("Project file", "<code>data/case.db</code>")]},
]
CAVEATS = [
    ("2017 does not add up", "Clearance jumps 30 points in 2017 and falls 40 in 2018. That is "
     "consistent with a reporting change, not a policing change."),
    ("Three sources, three time spans", "The series runs 1965–2025, the Post's map 2007–2017 "
     "and the city's feed 2014 onward. Numbers from different sources are not directly comparable."),
    ("The model barely predicts", "Best test accuracy is 0.550 against a 0.514 baseline. Weapon "
     "and victim–offender relationship, which matter most, are not in the data."),
    ("What-If is a model, not a promise", "It treats clearance as a dial with nothing else "
     "changing. It describes outcomes, not anyone's effort."),
]

# The libraries behind every number, grouped by job. Each line says what the library did in THIS
# project (checked against the imports in src/). Shown on the Sources & Method tab.
LIBRARIES = [
    ("Getting and cleaning the data", [
        ("requests", "Downloads the raw files (MAP's FBI archive, the Washington Post file) and "
                     "pages through the City of Dallas OpenData API."),
        ("pandas", "Loads MAP's 186,519 rows, keeps only Dallas PD (agency code TXDPD00), adds up "
                   "reported and cleared murders per year, and drops victim names on load."),
        ("sqlite3", "Banks the city's murder incidents in data/case.db, with rows that fail checks "
                    "kept in a separate quarantine table instead of deleted."),
        ("csv, re, datetime", "Plain-Python cleaning from weeks 2–7: reading files, regex for case "
                              "IDs, beats, dates and phone numbers, and date checks."),
    ]),
    ("Analysis", [
        ("statsmodels", "The week 12 regression of clearance on DFW unemployment (OLS)."),
        ("scikit-learn", "The week 13 models: 75/25 train/test split, logistic regression, "
                         "decision tree and neural network."),
        ("pytest", "Tests that check the dashboard's numbers against hand-worked values."),
    ]),
    ("Charts, map and site", [
        ("matplotlib", "The week 10 clearance trend chart."),
        ("folium", "The map of Dallas, one dot per homicide."),
        ("altair", "Every chart in this dashboard."),
        ("Streamlit", "This dashboard."),
        ("Jinja2", "Builds the plain-HTML website version from templates."),
    ]),
]


website_problem = website()
s = series()
lo, hi = int(s.year.min()), int(s.year.max())
early, late = pooled_rate(s, *EARLY), pooled_rate(s, LATE_FROM, hi)
WORDS = {10: "Ten in ten", 9: "Nine in ten", 8: "Eight in ten", 7: "Seven in ten", 6: "Six in ten"}

# ---- Year filter state: one range for the whole dashboard (hero card, Series, What-If).
# The slider itself is drawn under the hero; its value lives in st.session_state.years,
# so the hero card above it can already show the chosen years.
PRESETS = {"All years": (lo, hi), f"{EARLY[0]}–{EARLY[1]}": EARLY, f"Since {LATE_FROM}": (LATE_FROM, hi)}
if "years" not in st.session_state:
    st.session_state.years = (lo, hi)


def use_preset() -> None:
    """A quick-range button moves the slider."""
    if st.session_state.preset:
        st.session_state.years = PRESETS[st.session_state.preset]


def clear_preset() -> None:
    """Dragging the slider by hand un-highlights the quick-range button."""
    st.session_state.preset = None


years = st.session_state.years
view = window(s, *years)
reported, cleared = int(view.reported.sum()), int(view.cleared.sum())

# ---- Hero: sits on the slanted skyline photo (the background is drawn in app.css) ----
with st.container(key="hero"):
    with st.container(key="nav", horizontal=True, vertical_alignment="center"):
        st.markdown('<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">'
                    '<path d="M2 21V14h3v-3h3v6h2V6h3v4h2v-2l2-3 2 3v13z" fill="#FFFFFF"/></svg>',
                    unsafe_allow_html=True, width="content")
        # The app's name, styled as the brand in the top bar (app.css: .st-key-nav h1).
        st.title("The Dallas Clearance Project", anchor=False, width="content")
        st.space("stretch")
        # The static website (python -m src.build_site) is served by this same app from src/static/.
        st.link_button("Website version", "app/static/site/index.html", key="website",
                       disabled=website_problem is not None, help=website_problem)
        # Open data, literally (slide 12 stretch): hand the visitor the exact CSV.
        st.download_button("Download series (CSV) →", s.to_csv(index=False), "dallas_series.csv",
                           "text/csv", key="download")
    left, right = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with left:
        st.markdown(
            '<p class="eyebrow">Homicide clearance audit · Dallas Police Department</p>'
            f'<p class="headline">{WORDS.get(round(early * 10), f"{early:.0%} of")} Dallas homicides '
            f'were solved between {EARLY[0]} and {EARLY[1]}. Since {LATE_FROM}, {late:.0%}.</p>'
            f'<p class="lede">{len(s)} years of FBI data on {int(s.reported.sum()):,} Dallas '
            'homicides: how many were cleared, where cases went unsolved, and what it would take '
            'to close the gap.</p>', unsafe_allow_html=True)
    with right:
        with st.container(key="hero_card"):
            st.metric(f"Clearance rate, {years[0]}–{years[1]}", f"{cleared / reported:.1%}",
                      f"{change_pts(view):+.1f} pts")
            spark = alt.Chart(view).mark_area(line={"color": INDIGO, "strokeWidth": 2},
                                              color=INDIGO, opacity=0.10).encode(
                x=alt.X("year:Q", axis=None),
                y=alt.Y("clearance_pct:Q", axis=None, scale=alt.Scale(domain=[0, 100])),
                tooltip=["year", alt.Tooltip("clearance_pct", title="clearance %", format=".1f")])
            st.altair_chart(styled(spark, 90), width="stretch")
            with st.container(key="mini", horizontal=True):
                st.metric("Reported", f"{reported:,}")
                st.metric("Cleared", f"{cleared:,}")
                st.metric("Never cleared", f"{int(view.unsolved.sum()):,}")

with st.container(key="filters", horizontal=True, vertical_alignment="center", gap="medium"):
    st.slider("Year range", lo, hi, key="years", on_change=clear_preset, width=420)
    st.segmented_control("Quick range", list(PRESETS), key="preset", on_change=use_preset,
                         label_visibility="hidden")
    st.markdown(f'<p class="filter-summary">Showing {years[0]}–{years[1]} · {len(view)} years</p>',
                unsafe_allow_html=True, width="content")

if website_problem:
    st.warning(website_problem, icon=":material/link_off:")

# ---- The big numbers: two follow the filter, two are the fixed then-vs-now comparison ----
stats = [(f"{reported:,}", f"homicides reported in Dallas, {years[0]}–{years[1]}"),
         (f"{cleared / reported:.1%}", f"cleared by arrest or exceptional means, {years[0]}–{years[1]}"),
         (f"{early:.0%}", f"cleared in {EARLY[0]}–{EARLY[1]}"),
         (f"{late:.0%}", f"cleared in {LATE_FROM}–{hi}")]
st.markdown('<div class="stats">' + "".join(
    f'<div><p class="stat">{v}</p><p>{t}</p></div>' for v, t in stats) + "</div>",
    unsafe_allow_html=True)

# st.tabs makes the four tabs the slides ask for, plus the Methodology stretch tab.
tab_series, tab_audit, tab_map, tab_whatif, tab_model, tab_sources = st.tabs(
    ["Series", "Audit & Data Gaps", "Map", "What-If", "Model", "Sources & Method"])

with tab_series:
    section_head("Findings", "A sixty-year slide, with one year that does not add up.",
                 "<strong>Suspicious year: 2017.</strong> Clearance jumps to 80% in one year, then "
                 "falls to 40% in 2018. Consistent with a reporting change, not a policing change, "
                 "so we flag it instead of reading it as progress.")
    left, right = st.columns([2, 1])
    with left:
        with st.container(border=True, height="stretch"):
            panel_title("Clearance rate by year", "Share of reported homicides cleared, 0–100%")
            # scale=alt.Scale(domain=[0, 100]) locks the y-axis at 0–100% — week 10's honesty
            # rule. (st.line_chart would zoom the axis in and make dips look bigger.)
            line = alt.Chart(view).mark_area(
                line={"color": INDIGO, "strokeWidth": 2.5}, color=INDIGO, opacity=0.08).encode(
                x=alt.X("year:Q", title=None, axis=alt.Axis(format="d")),
                y=alt.Y("clearance_pct:Q", title="Clearance (%)", scale=alt.Scale(domain=[0, 100])),
                tooltip=["year", "reported", "cleared",
                         alt.Tooltip("clearance_pct", title="clearance %", format=".1f")],
            )
            # Week 10's suspicious year, marked in amber — only if it's inside the chosen range.
            flag = view[view.year == FLAG_YEAR]
            mark = alt.Chart(flag).mark_point(size=120, color=AMBER, filled=True, opacity=1).encode(
                x="year:Q", y="clearance_pct:Q")
            label = alt.Chart(flag).mark_text(align="right", dx=-10, dy=-12, color=AMBER_TEXT,
                                              fontWeight=600).encode(
                x="year:Q", y="clearance_pct:Q", text=alt.value(f"{FLAG_YEAR}: reporting change?"))
            # + layers the three charts on top of each other.
            st.altair_chart(styled(line + mark + label), width="stretch")
    with right:
        with st.container(border=True, height="stretch"):
            panel_title("Biggest year-over-year swings", f"Week 9 sanity check 3, {years[0]}–{years[1]}")
            rows = "".join(
                f'<tr><td>{int(r.year)}</td><td class="num">{r.clearance_pct:.1f}%</td>'
                f'<td class="num {"down" if r.change < 0 else "up"}">{r.change:+.1f} pts</td></tr>'
                for r in swings(view).itertuples())
            st.markdown('<table class="table"><thead><tr><th>Year</th><th class="num">Clearance</th>'
                        f'<th class="num">Change</th></tr></thead><tbody>{rows}</tbody></table>',
                        unsafe_allow_html=True)

    with st.container(border=True):
        panel_title("Reported vs cleared", "Homicides per year; the gap between them is the unsolved pile")
        # Two layers from the same rows: reported behind, cleared in front.
        # The legend is drawn from a two-row table, so altair knows both names and colours.
        x = alt.X("year:Q", title=None, axis=alt.Axis(format="d"))
        reported_area = alt.Chart(view).mark_area(color=REPORTED, opacity=0.55, line={"color": "#8C95B8"}).encode(
            x=x, y=alt.Y("reported:Q", title="Homicides"), tooltip=["year", "reported", "cleared"])
        cleared_area = alt.Chart(view).mark_area(color=INDIGO, opacity=0.45, line={"color": INDIGO}).encode(
            x=x, y="cleared:Q", tooltip=["year", "reported", "cleared"])
        legend = alt.Chart(pd.DataFrame({"count": ["reported", "cleared"]})).mark_point(opacity=0).encode(
            color=alt.Color("count:N", scale=alt.Scale(domain=["reported", "cleared"],
                                                        range=[REPORTED, INDIGO])))
        st.altair_chart(styled(reported_area + cleared_area + legend), width="stretch")

with tab_audit:
    # The two class deliverables this tab ships: the suspicious-year register (audit every year,
    # not one) and the reporting-gap audit (the city's own feed vs what went to the FBI).
    # All the arithmetic is in src/clearance.py and tested in tests/test_clearance.py.
    gap = city_vs_fbi(s, load_points())
    reg = audit_register(s, gap)
    flagged = reg[reg["findings"].map(len) > 0]

    section_head("Audit", "Every year, checked the same way.",
                 f"All {len(reg)} years, {lo}–{hi}, go through the same checks: a solve rate over 100% "
                 f"(impossible), a swing of {SWING_PTS}+ points from the year before, a one-year spike "
                 f"that snaps back, the FBI and the city's own data {GAP_PTS}+ points apart, and "
                 "published corrections. A flag means \"check this year\", not \"this year is wrong\".")
    a1, a2, a3 = st.columns(3)
    a1.metric("Years checked", f"{len(reg)}", border=True)
    a2.metric("Years flagged", f"{len(flagged)}", border=True)
    a3.metric("Rates over 100%", f"{int((reg.clearance_pct > 100).sum())}", border=True)
    with st.container(border=True):
        panel_title("Flagged years", "What each check found · this table ignores the year filter")
        rows = "".join(
            f'<tr><td>{int(r.year)}</td><td class="num">{r.clearance_pct:.1f}%</td>'
            f'<td style="padding-left:28px">{"<br>".join(r.findings)}</td></tr>' for r in flagged.itertuples())
        st.markdown('<table class="table"><thead><tr><th>Year</th><th class="num">FBI solve rate</th>'
                    f'<th style="padding-left:28px">Finding</th></tr></thead><tbody>{rows}</tbody></table>', unsafe_allow_html=True)
        with st.expander(f"Show all {len(reg)} years"):
            st.dataframe(reg.assign(findings=reg["findings"].map(lambda f: "; ".join(f) or "No flags"))
                         [["year", "reported", "cleared", "clearance_pct", "change", "findings"]],
                         hide_index=True, width="stretch",
                         column_config={"clearance_pct": st.column_config.NumberColumn("solve rate %", format="%.1f"),
                                        "change": st.column_config.NumberColumn("change (pts)", format="%+.1f")})

    section_head("Data gaps", "The FBI numbers and the city's own data disagree.",
                 f"For {int(gap.year.min())}–{int(gap.year.max())}, the years both cover, we lined up what "
                 "Dallas reported to the FBI against the City of Dallas OpenData incident feed. They "
                 "differ every year. We document the gap; we do not pick a winner.")
    worst = gap.loc[gap.rate_gap_pts.abs().idxmax()]
    g1, g2, g3 = st.columns(3)
    g1.metric("Murders reported to the FBI", f"{int(gap.fbi_murders.sum()):,}", border=True)
    g2.metric("Murders in the city's public feed", f"{int(gap.city_murders.sum()):,}",
              f"{gap.city_murders.sum() / gap.fbi_murders.sum() - 1:.0%}", delta_color="off", border=True)
    g3.metric(f"Biggest solve-rate gap ({int(worst.year)})", f"{worst.rate_gap_pts:+.1f} pts",
              f"FBI {worst.fbi_rate_pct:.0f}% vs city {worst.city_rate_pct:.0f}%", delta_color="off", border=True)
    left, right = st.columns([3, 2])
    with left:
        with st.container(border=True, height="stretch"):
            panel_title("Solve rate: FBI vs the city's own feed", "Share of murders cleared, 0–100%")
            long = gap.melt("year", ["fbi_rate_pct", "city_rate_pct"], var_name="source", value_name="pct")
            long["source"] = long.source.map({"fbi_rate_pct": "Reported to FBI",
                                              "city_rate_pct": "City OpenData feed"})
            lines = alt.Chart(long).mark_line(point=True, strokeWidth=2.5).encode(
                x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("pct:Q", title="Solved (%)", scale=alt.Scale(domain=[0, 100])),
                color=alt.Color("source:N", scale=alt.Scale(
                    domain=["Reported to FBI", "City OpenData feed"], range=[INDIGO, AMBER])),
                tooltip=["year", "source", alt.Tooltip("pct", title="solved %", format=".1f")])
            st.altair_chart(styled(lines, 300), width="stretch")
    with right:
        with st.container(border=True, height="stretch"):
            panel_title("Year by year", "Murders counted and share solved, by source")
            rows = "".join(
                f'<tr><td>{int(r.year)}</td><td class="num">{int(r.fbi_murders)}</td>'
                f'<td class="num">{int(r.city_murders)}</td><td class="num">{r.fbi_rate_pct:.0f}%</td>'
                f'<td class="num">{r.city_rate_pct:.0f}%</td></tr>' for r in gap.itertuples())
            st.markdown('<table class="table"><thead><tr><th>Year</th><th class="num">FBI murders</th>'
                        '<th class="num">City murders</th><th class="num">FBI solved</th>'
                        f'<th class="num">City solved</th></tr></thead><tbody>{rows}</tbody></table>',
                        unsafe_allow_html=True)
    st.markdown('<div class="features">' + "".join(f"<div><h3>{h}</h3><p>{b}</p></div>" for h, b in [
        ("Different clock", "The FBI counts a clearance in the year a case is solved, old cases "
         "included. The city feed ties each murder to the year it happened and shows its status today. "
         "A batch of old cases cleared in one year lifts only the FBI rate, which fits 2017."),
        ("Different labels", "We counted incidents labelled MURDER or HOMICIDE. Killings filed under "
         "other offense names would be missing from the city column."),
        ("Missing pieces", "15 city murders had no location and are not counted. The feed starts in "
         "June 2014, so 2014 is partial; 2025 is partial in both sources."),
        ("What it means", "Neither column is the true one. Until Dallas publishes both counts on the "
         "same definition, any single clearance rate for the city should be quoted with its source."),
    ]) + "</div>", unsafe_allow_html=True)

with tab_map:
    section_head("Map", "Where cases went unsolved.",
                 "One dot per homicide: orange is still open with no arrest, green was closed. "
                 "The dots follow the year filter. Two sources cover different years, so pick one; "
                 "switch the background (streets, light grey, satellite) in the map's top-right corner.")
    pts = load_points()
    # Two sources cover different years, so the visitor picks one. required=True means
    # one is always selected (clicking the active one again won't clear it).
    source = st.segmented_control("Source", [WAPO, CITY], default=WAPO, required=True)
    # The year filter at the top filters the dots, like every other panel.
    shown = pts[(pts.source == source) & pts.year.between(*years)]

    if shown.empty:
        st.info(f"No cases from {source} in {years[0]}–{years[1]}. "
                "Move the year range into the years this source covers.")
    else:
        # Three numbers for exactly the dots on the map.
        m1, m2, m3 = st.columns(3)
        m1.metric("Cases on the map", f"{len(shown):,}", border=True)
        m2.metric("Open / no arrest", f"{int(shown.unsolved.sum()):,}", border=True)
        m3.metric("Share unsolved", f"{shown.unsolved.mean():.0%}", border=True)
        with st.container(border=True, key="map_card"):
            # The range actually covered, which can be narrower than the filter's.
            y0, y1 = int(shown.year.min()), int(shown.year.max())
            panel_title(f"Where cases went unsolved, {y0}–{y1}",
                        "Orange = open / no arrest · green = closed · switch the background top-right")
            # st.iframe shows the map page. (It replaces st.components.v1.html, which
            # Streamlit is retiring.)
            st.iframe(map_html(source, *years), height=620)
    st.caption("Unsolved: the Post's 'Open/No arrest', or the city's 'Open' or 'Suspended' status. "
               "The two sources count cases differently; see week 11's audit.")

with tab_whatif:
    section_head("What-If", "What if Dallas had held a different clearance rate?",
                 f"Move the dial to apply one clearance rate to every year in {years[0]}–{years[1]}. "
                 "Years already above the dial add nothing.")
    left, right = st.columns([1, 2])
    with left:
        with st.container(border=True, height="stretch"):
            # 30 to 90, starting at 62.
            base = st.slider("Counterfactual clearance %", 30, 90, 62)
            cf = view.assign(extra=whatif_extra(view, base))
            st.metric(f"Additional cases cleared, {years[0]}–{years[1]}", f"{int(cf.extra.sum()):,}")
            # The honesty caption. Non-negotiable (slide 5): a model, a dial, outcomes not effort.
            st.caption("A model, not a promise. Assumes the clearance rate is a dial and nothing "
                       "else changes. It says what outcomes would have been if rates had matched, "
                       "not that anyone tried less hard.")
    with right:
        with st.container(border=True, height="stretch"):
            panel_title("Additional cases by year",
                        "Cases that would have been cleared at the dial's rate, minus those that were")
            extra_bars = alt.Chart(cf).mark_bar(color=INDIGO, opacity=0.85).encode(
                x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0, values=list(
                    range((years[0] + 9) // 10 * 10, years[1] + 1, 10 if len(cf) > 20 else 2)))),
                y=alt.Y("extra:Q", title="Additional cases"),
                tooltip=["year", alt.Tooltip("extra", title="additional cases", format=".0f")])
            st.altair_chart(styled(extra_bars, 260), width="stretch")

    # ---- The What-If with outside data: DFW unemployment from FRED (week 12's factor). ----
    section_head("What-If, with outside data", "What if DFW unemployment had been different?",
                 "Outside the crime data: the Dallas–Fort Worth unemployment rate from FRED "
                 "(Federal Reserve Bank of St. Louis), 1990–2025. Move the dial to see the clearance "
                 "rate our week 12 regression would expect.")
    um = unemployment_years(s)
    a, b = unemployment_line(um)
    left, right = st.columns([1, 2])
    with left:
        with st.container(border=True, height="stretch"):
            u = st.slider("DFW unemployment rate %", 3.0, 9.0, 5.0, 0.1)
            expected = a + b * u
            st.metric("Clearance the model expects", f"{expected:.1f}%",
                      f"{expected - (a + b * um.unemployment.mean()):+.1f} pts vs an average year",
                      delta_color="off")
            st.caption(f"Not significant: p = 0.10, R² = 0.08, n = {len(um)} years. The line tilts "
                       "slightly up, the opposite of our prediction, but the years scatter widely "
                       "around it, so read it as no detectable association, not a forecast. "
                       "Association only, not cause; 2025 is a partial year.")
    with right:
        with st.container(border=True, height="stretch"):
            panel_title("Each year: unemployment vs clearance",
                        "One dot per year, 1990–2025 · line = week 12 regression · amber = your dial")
            dots = alt.Chart(um).mark_circle(size=70, color=INDIGO, opacity=0.7).encode(
                x=alt.X("unemployment:Q", title="DFW unemployment (%)", scale=alt.Scale(domain=[2.5, 9])),
                y=alt.Y("clearance_pct:Q", title="Clearance (%)", scale=alt.Scale(domain=[0, 100])),
                tooltip=["year", alt.Tooltip("unemployment", title="unemployment %"),
                         alt.Tooltip("clearance_pct", title="clearance %", format=".1f")])
            fit = alt.Chart(pd.DataFrame({"unemployment": [3.0, 9.0]}).assign(
                clearance_pct=lambda d: a + b * d.unemployment)).mark_line(
                color=SOFT, strokeDash=[6, 4]).encode(x="unemployment:Q", y="clearance_pct:Q")
            pick = alt.Chart(pd.DataFrame({"unemployment": [u], "clearance_pct": [expected]})).mark_point(
                size=220, color=AMBER, filled=True, opacity=1).encode(x="unemployment:Q", y="clearance_pct:Q")
            st.altair_chart(styled(dots + fit + pick, 300), width="stretch")

with tab_model:
    section_head("Model", "Can a model tell which cases go unsolved? Barely.",
                 "Trained on City of Dallas OpenData murders from 2014 on, using year, month, place "
                 "type, police division and location. None of the models does much better than "
                 "always guessing the most common outcome.")
    imp = importances()
    left, right = st.columns([1, 1])
    with left:
        with st.container(border=True):
            panel_title("What the tree model leaned on", "Week 13 · decision tree importances")
            # Only the features the tree actually used — the rest are 0 and would be empty bars.
            used = imp[imp > 0].rename_axis("feature").reset_index(name="importance")
            imp_bars = alt.Chart(used).mark_bar(color=INDIGO, cornerRadiusEnd=4).encode(
                x=alt.X("importance:Q", title="Importance"),
                y=alt.Y("feature:N", title=None, sort="-x"),
                tooltip=["feature", alt.Tooltip("importance", format=".3f")])
            st.altair_chart(styled(imp_bars, 220), width="stretch")
            st.caption("With test accuracy this close to the baseline, these splits are more likely "
                       "noise than signal.")
    with right:
        with st.container(border=True, height=520):
            # Week 13's notes, including the three careful sentences, shown as written.
            st.markdown(Path("reports/model_notes.md").read_text(encoding="utf-8"))

with tab_sources:
    section_head("Sources and method", "Where every number comes from.",
                 "Three public datasets, each used for one part of the dashboard. Nothing is "
                 "estimated by hand: every figure is printed by a script you can rerun.")
    for n, src in enumerate(SOURCES, start=1):
        details = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in src["rows"])
        chips = "".join(f'<span class="chip">{u}</span>' for u in src["used"])
        st.markdown(
            f'<article class="source"><div class="source-top"><div class="source-title">'
            f'<span class="num-tile">{n}</span><div><h3>{src["title"]}</h3><p>{src["publisher"]}</p>'
            f'</div></div><a href="{src["url"]}" target="_blank">{src["link"]} ↗</a></div>'
            f'<p class="used">Used in {chips}</p><dl>{details}</dl></article>',
            unsafe_allow_html=True)

    section_head("Libraries", "The Python libraries we used, and what each one did.",
                 "Exact versions are pinned in requirements.txt, so the same code gives the same "
                 "numbers on any machine.")
    cols = st.columns(len(LIBRARIES), gap="medium")
    for col, (group, items) in zip(cols, LIBRARIES):
        with col:
            with st.container(border=True, height="stretch"):
                st.markdown(f"#### {group}")
                for name, what in items:
                    st.markdown(f"**`{name}`** {what}")

    section_head("Read before you quote", "What the data can and cannot say.", "")
    st.markdown('<div class="features">' + "".join(
        f"<div><h3>{t}</h3><p>{b}</p></div>" for t, b in CAVEATS) + "</div>", unsafe_allow_html=True)

    left, right = st.columns([3, 2], gap="medium")
    with left:
        with st.container(border=True, key="rebuild"):
            st.markdown("#### Rebuild it yourself")
            st.caption("From a fresh clone, after `pip install -r requirements.txt`:")
            st.code("python -m src.get_data      # MAP + Washington Post files\n"
                    "python -m src.series        # reports/dallas_series.csv\n"
                    "python -m src.casemap       # reports/dallas_map.html\n"
                    "python -m src.fetch_city    # Dallas OpenData (DALLAS_APP_TOKEN in .env)\n"
                    "python -m src.predict       # reports/model_notes.md\n"
                    "streamlit run src/app.py", language="bash")
    with right:
        with st.container(border=True, height="stretch"):
            st.markdown("#### Photo")
            st.caption("Dallas night skyline by Carol M. Highsmith, Library of Congress, Carol M. "
                       "Highsmith Archive. Public domain, via "
                       "[Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Dallas_night_skyline.jpg).")

st.markdown(
    '<div class="footer"><p><strong>The Dallas Clearance Project</strong> · DayOne · ITSS/OPRE 3312</p>'
    '<p>Sources: FBI UCR via Murder Accountability Project · Washington Post Unsolved Homicide '
    'Database · City of Dallas OpenData. Aggregate analysis only. Skyline photo: Carol M. '
    'Highsmith, Library of Congress (public domain).</p></div>', unsafe_allow_html=True)
