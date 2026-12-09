# tests/test_site.py — the website (src/build_site.py) says what the data says.
# Run from the repo root with:  pytest
import re

import pandas as pd

from src.build_site import build


def test_site_builds_with_numbers_from_the_series(tmp_path):
    out = build(tmp_path)
    s = pd.read_csv("reports/dallas_series.csv")
    html = (out / "index.html").read_text(encoding="utf-8")
    # The headline totals are the series' totals, not typed-in numbers.
    assert f"{int(s.reported.sum()):,}" in html
    assert f"{s.cleared.sum() / s.reported.sum():.1%}" in html
    # Years in the swings table print as years, not floats like 2018.0.
    assert not re.search(r"<td>\d{4}\.0</td>", html)


def test_every_local_link_points_at_a_file_that_exists(tmp_path):
    out = build(tmp_path)
    for page in ("index.html", "sources.html"):
        html = (out / page).read_text(encoding="utf-8")
        for target in re.findall(r'(?:href|src)="(?![a-z]+:)([^"#]+)', html):
            assert (out / target).exists(), f"{page} links to missing {target}"
