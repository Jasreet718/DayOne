# src/clearance.py — the arithmetic the dashboard shows, kept out of app.py.
# The roadmap rule: "14 computes nothing. If the dashboard needs a number the earlier
# weeks did not produce, the fix goes in src/ and reports/, not in app.py."
# Every function takes week 9's series (reports/dallas_series.csv) and returns numbers.

import numpy as np
import pandas as pd


def load_series(path: str = "reports/dallas_series.csv") -> pd.DataFrame:
    """Week 9's series plus two derived columns: clearance in percent, and unsolved."""
    s = pd.read_csv(path)
    s["clearance_pct"] = s.clearance * 100
    s["unsolved"] = s.reported - s.cleared
    return s


def window(s: pd.DataFrame, lo: int, hi: int) -> pd.DataFrame:
    """The years lo..hi, both ends included. .copy() so callers can add columns safely."""
    return s[s.year.between(lo, hi)].copy()


def pooled_rate(s: pd.DataFrame, lo: int, hi: int) -> float:
    """Clearance over a span of years: total cleared / total reported.
    Not the average of the yearly rates, which would weight a 116-case year
    the same as a 500-case year."""
    v = window(s, lo, hi)
    return v.cleared.sum() / v.reported.sum()


def change_pts(view: pd.DataFrame) -> float:
    """Last year's clearance minus the first year's, in percentage points."""
    return view.clearance_pct.iloc[-1] - view.clearance_pct.iloc[0]


def swings(view: pd.DataFrame, n: int = 6) -> pd.DataFrame:
    """Week 9 sanity check 3 inside the chosen years: change from the year before,
    biggest moves first (a fall counts as much as a rise)."""
    out = view[["year", "clearance_pct"]].copy()
    out["change"] = out.clearance_pct.diff()
    out = out.dropna()
    return out.reindex(out.change.abs().sort_values(ascending=False).index).head(n)


def whatif_extra(view: pd.DataFrame, rate_pct: float) -> pd.Series:
    """Cases that WOULD have been cleared at rate_pct, minus those that were, per year.
    .clip(lower=0) so years that beat the dial don't cancel out years that fell short."""
    return (view.reported * rate_pct / 100 - view.cleared).clip(lower=0)


def unemployment_years(s: pd.DataFrame, path: str = "reports/fred_unemployment.csv") -> pd.DataFrame:
    """Week 12's outside data: DFW unemployment (FRED series LAUMT481910000000003A), one row
    per year, joined to the clearance series. FRED starts in 1990, so this is 1990 onward."""
    return s.merge(pd.read_csv(path), on="year", how="inner")


def unemployment_line(m: pd.DataFrame) -> tuple[float, float]:
    """The week 12 regression line, clearance_pct = a + b * unemployment.
    Same numbers as src/factor.py's OLS (b = 1.973 on 1990-2025)."""
    b, a = np.polyfit(m.unemployment, m.clearance_pct, 1)
    return a, b


def city_vs_fbi(s: pd.DataFrame, points: pd.DataFrame) -> pd.DataFrame:
    """The reporting gap: per year, what Dallas reported to the FBI (week 9's series) next to
    the city's own public incident feed (week 11, the City rows of reports/map_points.csv).
    The two count differently, so the gap is documented, not explained away:
      - FBI clearances count in the year a case is CLEARED, old cases included;
      - the city feed ties each murder to the year it happened and shows its status today."""
    city = (points[points.source.str.startswith("City")]
            .groupby("year").agg(city_murders=("unsolved", "size"), city_unsolved=("unsolved", "sum")))
    out = s.set_index("year")[["reported", "cleared"]].join(city, how="inner").reset_index()
    out = out.rename(columns={"reported": "fbi_murders", "cleared": "fbi_cleared"})
    out["fbi_rate_pct"] = 100 * out.fbi_cleared / out.fbi_murders
    out["city_rate_pct"] = 100 * (1 - out.city_unsolved / out.city_murders)
    out["rate_gap_pts"] = out.fbi_rate_pct - out.city_rate_pct
    return out


SWING_PTS = 15    # a year-over-year move this big gets a second look
GAP_PTS = 10      # FBI vs city solve rates this far apart get flagged

# Facts from outside the data files, each with its public source.
KNOWN = {2020: "Three published numbers: Dallas PD 78%, FBI records 39% (CBS News, 2022), "
               "FBI data today 52.6%. Dallas corrected its reporting for this year.",
         2025: "Partial year: still being reported, numbers may change."}


def audit_register(s: pd.DataFrame, gap: pd.DataFrame) -> pd.DataFrame:
    """Audit every year, not one: run the same checks on all 61 years and list what each flags.
    Checks: rate over 100% (impossible), a one-year spike that snaps back, a big year-over-year
    swing, the FBI and the city's own feed disagreeing, and known facts (KNOWN)."""
    a = s[["year", "reported", "cleared", "clearance_pct"]].copy()
    a["change"] = a.clearance_pct.diff()
    nxt = a.change.shift(-1)
    city = gap.set_index("year").city_rate_pct
    findings = []
    for r, n in zip(a.itertuples(), nxt):
        f = []
        if r.clearance_pct > 100:
            f.append("Clearance over 100%: impossible")
        if pd.notna(r.change) and abs(r.change) >= SWING_PTS:
            if pd.notna(n) and abs(n) >= SWING_PTS and r.change * n < 0:
                f.append(f"One-year spike: {r.change:+.0f} pts, then {n:+.0f} the next year")
            else:
                f.append(f"Big swing: {r.change:+.0f} pts from the year before")
        if r.year in city.index and abs(r.clearance_pct - city[r.year]) >= GAP_PTS:
            f.append(f"FBI {r.clearance_pct:.0f}% vs the city's own data {city[r.year]:.0f}%")
        if r.year in KNOWN:
            f.append(KNOWN[r.year])
        findings.append(f)
    a["findings"] = findings
    return a
