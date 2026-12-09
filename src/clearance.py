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
