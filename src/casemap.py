"""Put Dallas homicides on a map, colored by whether the case was solved.

Run: python -m src.casemap
Writes reports/dallas_map.html (the WaPo map from week 10) and reports/map_points.csv,
the points the dashboard filters by year. The dashboard imports build_map() from here.
"""

import sqlite3                        # reads the city feed in data/case.db (week 11)
from pathlib import Path

import pandas as pd                   # pandas reads the CSV into a table
import folium                         # folium builds the map as an html file

WAPO = "Washington Post, 2007–2017"
CITY = "City of Dallas, 2014–2026"
# Esri's free tiles. The handout's "cartodbpositron" now needs a paid key and draws
# "API KEY REQUIRED" instead of Dallas. {z}/{y}/{x} is the tile address Leaflet fills in.
ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/"


def load_points() -> pd.DataFrame:
    """One row per case: source, year, lat, lon, unsolved (1/0). No names, no case numbers."""
    w = pd.read_csv("data/wapo_dallas.csv")                # 1,567 Dallas cases, 2007 to 2017
    wapo = pd.DataFrame({
        "source": WAPO,
        "year": w.reported_date.astype(str).str[:4].astype(int),   # 20100315 -> 2010
        "lat": w.lat, "lon": w.lon,
        # unsolved = nobody was ever arrested, same rule as the week 10 colours
        "unsolved": (w.disposition == "Open/No arrest").astype(int),
    })
    frames = [wapo]

    # The city's own feed from week 11, if this laptop has built case.db.
    if Path("data/case.db").exists():
        con = sqlite3.connect("data/case.db")
        c = pd.read_sql("SELECT incidentnum, servyr, status, lat, lon FROM incidents", con)
        con.close()
        c = c.drop_duplicates(subset="incidentnum")        # one dot per incident, not per victim
        frames.append(pd.DataFrame({
            "source": CITY, "year": c.servyr, "lat": c.lat, "lon": c.lon,
            # unsolved = Open or Suspended, same rule as week 13's model
            "unsolved": c.status.isin(["Open", "Suspended"]).astype(int),
        }))

    points = pd.concat(frames, ignore_index=True)
    # A row with no lat or lon cannot be drawn, so drop it and say how many went.
    before = len(points)
    points = points.dropna(subset=["lat", "lon"])
    print(f"dropped {before - len(points)} rows with no coordinates")
    return points


def build_map(points: pd.DataFrame, title: str) -> folium.Map:
    """A Dallas street map with one dot per case: orange = unsolved, green = solved."""
    # location is the middle of Dallas. zoom_start 11 fits the whole city.
    m = folium.Map(location=[32.78, -96.80], zoom_start=11, tiles=None)
    # The city itself: streets, highways and neighborhood names. attr is Esri's credit line.
    folium.TileLayer(ESRI + "World_Street_Map/MapServer/tile/{z}/{y}/{x}",
                     attr="Tiles &copy; Esri", name="Dallas streets").add_to(m)
    # A plain grey version of the same city, so the orange and green dots stand out more.
    folium.TileLayer(ESRI + "Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
                     attr="Tiles &copy; Esri", name="Light grey", show=False).add_to(m)
    # Esri's free satellite photo of the city, for anyone who wants to see the ground itself.
    folium.TileLayer(ESRI + "World_Imagery/MapServer/tile/{z}/{y}/{x}",
                     attr="Tiles &copy; Esri, Maxar, Earthstar Geographics",
                     name="Satellite", show=False).add_to(m)

    for _, row in points.iterrows():  # one turn per case
        color = "orange" if row.unsolved == 1 else "green"
        folium.CircleMarker(
            location=[row.lat, row.lon],  # where to put the dot
            radius=3, color=color, fill=True, fill_opacity=0.6, weight=1,
        ).add_to(m)                   # stick this dot on the map

    # A map with no key is not evidence, so the legend says what the colors mean.
    # The counts come from the points drawn, so they stay right when the dashboard filters.
    n_open = int(points.unsolved.sum())
    legend = f"""
    <div style="position:fixed;bottom:30px;left:30px;background:white;padding:8px 12px;
    border:1px solid #999;font-family:sans-serif;font-size:13px;z-index:9999">
    <b>{title}</b><br>
    <span style="color:orange">&#9679;</span> Open / no arrest ({n_open:,})<br>
    <span style="color:green">&#9679;</span> Closed ({len(points) - n_open:,})
    </div>"""
    m.get_root().html.add_child(folium.Element(legend))

    # The switcher in the top-right corner: pick "Dallas streets" or "Light grey".
    folium.LayerControl(collapsed=False).add_to(m)
    return m


if __name__ == "__main__":
    points = load_points()
    # The dashboard reads this, so it can redraw the map for any year range.
    points.to_csv("reports/map_points.csv", index=False)
    print(f"wrote reports/map_points.csv with {len(points)} points")

    # Week 10's artifact, unchanged in content: the WaPo cases only.
    wapo = points[points.source == WAPO]
    m = build_map(wapo, "Dallas homicides 2007&ndash;2017 &middot; Washington Post")
    m.save("reports/dallas_map.html")  # save it, same as the chart. it opens in any browser.
    print(f"wrote reports/dallas_map.html with {len(wapo)} markers")
