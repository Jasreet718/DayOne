# tests/test_clearance.py — the dashboard's numbers, checked against hand-worked values.
# Run from the repo root with:  pytest
import pandas as pd
import pytest

from src.clearance import change_pts, load_series, pooled_rate, swings, whatif_extra, window


@pytest.fixture
def s():
    return load_series()


def test_pooled_rate_is_total_cleared_over_total_reported():
    tiny = pd.DataFrame({"year": [1, 2], "reported": [100, 300], "cleared": [90, 150]})
    # (90 + 150) / (100 + 300) = 0.60, not the 0.70 average of 0.9 and 0.5.
    assert pooled_rate(tiny, 1, 2) == pytest.approx(0.60)


def test_full_series_totals(s):
    assert int(s.reported.sum()) == 14157
    assert int(s.cleared.sum()) == 10030
    assert pooled_rate(s, 2014, 2025) == pytest.approx(1168 / 2164)


def test_window_includes_both_ends(s):
    v = window(s, 2014, 2025)
    assert v.year.min() == 2014 and v.year.max() == 2025 and len(v) == 12


def test_change_and_swings(s):
    v = window(s, 2014, 2025)
    assert change_pts(v) == pytest.approx(-6.0, abs=0.05)
    top = swings(v)
    assert list(top.year[:2]) == [2018, 2017]      # the 2017-2018 reporting change


def test_whatif_never_negative_and_matches_the_dashboard(s):
    extra = whatif_extra(s, 62)
    assert (extra >= 0).all()
    assert round(extra.sum()) == 274


def test_unemployment_line_matches_week12(s):
    from src.clearance import unemployment_line, unemployment_years
    m = unemployment_years(s)
    assert len(m) == 36 and m.year.min() == 1990          # FRED starts in 1990
    a, b = unemployment_line(m)
    assert b == pytest.approx(1.973, abs=0.001)            # factor_writeup.md's coef


def test_city_vs_fbi_gap(s):
    from src.clearance import city_vs_fbi
    gap = city_vs_fbi(s, pd.read_csv("reports/map_points.csv")).set_index("year")
    assert gap.index.min() == 2014                       # the city feed starts in June 2014
    assert gap.loc[2017, "fbi_rate_pct"] == pytest.approx(79.6, abs=0.05)
    assert gap.loc[2017, "city_rate_pct"] == pytest.approx(53.6, abs=0.05)
    assert (gap.fbi_murders > gap.city_murders).all()    # the feed holds fewer every year


def test_audit_register_checks_every_year(s):
    from src.clearance import audit_register, city_vs_fbi
    reg = audit_register(s, city_vs_fbi(s, pd.read_csv("reports/map_points.csv"))).set_index("year")
    assert len(reg) == 61                                # every year, 1965-2025
    assert any("One-year spike" in f for f in reg.loc[2017, "findings"])
    assert any("city's own data" in f for f in reg.loc[2017, "findings"])
    assert any("One-year spike" in f for f in reg.loc[1974, "findings"])
    assert reg.loc[1990, "findings"] == []                  # a quiet year stays unflagged
