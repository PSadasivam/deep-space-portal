"""Tests for the /andromeda Deep Research page."""

import re
import json
from pathlib import Path

import pytest

from app import app

TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_andromeda_page_renders_reproduced_numbers(client):
    resp = client.get("/andromeda")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    for expected in ("52.3%", "90.1%", "Gaia Data Release 4", "/images/andromeda_futures.png",
                     "/images/andromeda_futures_large.png", "not a figure taken from either paper",
                     "HOW TO READ THIS EQUATION"):
        assert expected in html


@pytest.mark.parametrize("name", ["andromeda_futures.png", "andromeda_futures_large.png"])
def test_andromeda_figure_is_served(client, name):
    resp = client.get(f"/images/{name}")
    assert resp.status_code == 200
    assert resp.mimetype == "image/png"


def test_andromeda_in_sitemap(client):
    sitemap = client.get("/sitemap.xml").get_data(as_text=True)
    assert "https://prabhusadasivam.com/andromeda</loc>" in sitemap
    assert "https://prabhusadasivam.com/andromeda/forecast</loc>" in sitemap
    assert "https://prabhusadasivam.com/andromeda/dr4-update</loc>" in sitemap


def test_forecast_page_states_threshold_and_rule(client):
    resp = client.get("/andromeda/forecast")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    for expected in ("90.1%", "95.1%", "85.1%", "Gaia Data Release 4", "/images/andromeda_forecast_map.png",
                     "/images/andromeda_forecast_map_large.png", "pre-dr4-forecast-v1", "Change nothing else"):
        assert expected in html


def test_andromeda_page_links_to_forecast(client):
    assert 'href="/andromeda/forecast"' in client.get("/andromeda").get_data(as_text=True)


@pytest.mark.parametrize("path, here, other", [("/andromeda", 1, "/andromeda/forecast"),
                                               ("/andromeda/forecast", 2, "/andromeda"),
                                               ("/andromeda/dr4-update", 5, "/andromeda")])
def test_stage_roadmap_marks_current_stage_and_links_the_other(client, path, here, other):
    html = client.get(path).get_data(as_text=True)
    assert "The research in five stages" in html
    assert html.count("You are here") == 1
    assert html.index("You are here") > html.index(f"Stage {here}<")
    assert f'class="stage-link" href="{other}"' in html


@pytest.mark.parametrize("name", ["andromeda_forecast_map.png", "andromeda_forecast_map_large.png"])
def test_forecast_figure_is_served(client, name):
    resp = client.get(f"/images/{name}")
    assert resp.status_code == 200
    assert resp.mimetype == "image/png"


def test_dr4_page_reports_every_convention_from_downloadable_snapshot(client):
    response = client.get("/andromeda/dr4-update")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    data_response = client.get("/images/andromeda_dr4_results.json")
    assert data_response.status_code == 200
    data = json.loads(data_response.data)
    assert [row["merged"] for row in data["rows"]] == [9010, 0, 0, 122]
    for row in data["rows"]:
        match = re.search(rf'<tr data-scenario="{row["key"]}".*?</tr>', html, re.S)
        assert match is not None
        assert f'{row["merged"]:,} / {row["n"]:,}' in match[0]
        assert f'{row["percent"]:.2f}%' in match[0]
    for expected in ("0&ndash;0.0384%", "1.023&ndash;1.455%", "-90.10 pp", "-88.88 pp",
                     "Zero sampled events does not establish zero astrophysical probability",
                     "Publication is an invitation to validation, not validation itself",
                     "approved after the measurements became public",
                     "No forecast-map extrapolation was performed",
                     "https://github.com/PSadasivam/andromeda-research/issues/1",
                     f'git checkout {data["runner_commit"]}',
                     f'/blob/{data["results_commit"]}/docs/dr4-m31-only-update.md'):
        assert expected in html
    assert "solar-track and three-clock work continue separately" in html
    assert len(re.findall(r'class="zoomable"', html)) == 3


def test_pericentre_comparison_includes_physical_times_and_finite_denominators(client):
    html = client.get("/andromeda/dr4-update").get_data(as_text=True)
    table = re.search(r'<table id="dr4-encounter">.*?</table>', html, re.S)[0]
    for expected in ("5.222 Gyr", "1.624 Gyr", "26.2 kpc", "696.76 kpc",
                     "85,400", "2.27 million", "9,952 / 10,000", "9,996 / 10,000",
                     "90.10%", "0.00%", ">48<", ">4<"):
        assert expected in table
    for expected in ("26.6-fold increase", "not a matched pair of trajectories",
                     "centre reassignment", "Representative trajectory-level checks"):
        assert expected in html


@pytest.mark.parametrize("path", ["/andromeda", "/andromeda/forecast"])
def test_existing_pages_link_update_without_losing_reference(client, path):
    html = client.get(path).get_data(as_text=True)
    assert 'href="/andromeda/dr4-update"' in html
    assert "90.1%" in html
    if path.endswith("/forecast"):
        assert "below remains the original 1 November record" in html
        assert "95.1%" in html and "85.1%" in html


@pytest.mark.parametrize("name", [
    "andromeda_dr4_results.png", "andromeda_dr4_results_large.png",
    "andromeda_dr4_inputs.png", "andromeda_dr4_inputs_large.png",
    "andromeda_dr4_pericentre.png", "andromeda_dr4_pericentre_large.png",
])
def test_dr4_generated_chart_is_served(client, name):
    response = client.get(f"/images/{name}")
    assert response.status_code == 200
    assert response.mimetype == "image/png"
    assert response.data.startswith(b"\x89PNG\r\n\x1a\n")


def test_dr4_plotting_source_can_be_downloaded(client):
    response = client.get("/images/andromeda_dr4_plot.py")
    assert response.status_code == 200
    assert b"def publication_data():" in response.data


@pytest.mark.parametrize("template", sorted(p.name for p in TEMPLATES.glob("*.html")
                                            if 'href="/mars">Mars (1993)' in p.read_text(encoding="utf-8")
                                            or 'href="/mars" class="active">Mars (1993)' in p.read_text(encoding="utf-8")))
def test_every_deep_research_menu_lists_andromeda(template):
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    mars_links = len(re.findall(r'href="/mars"[^>]*>Mars \(1993\)', text))
    assert len(re.findall(r'href="/andromeda"', text)) >= mars_links
