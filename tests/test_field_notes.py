"""Field Notes series: pages render, are discoverable, and keep to ADR-008 (aggregates only, public sources)."""

import re

import pytest

from app import app

NOTE = "/field-notes/better-at-looking"


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["RATELIMIT_ENABLED"] = False
    with app.test_client() as client:
        yield client


def test_index_lists_the_note(client):
    html = client.get("/field-notes").get_data(as_text=True)
    assert f'href="{NOTE}"' in html
    assert "not the archive itself" in html


def test_note_states_its_figures_sources_and_prediction(client):
    html = client.get(NOTE).get_data(as_text=True)
    assert html.count("34,034 passes in all") == 1 and "as &ldquo;34,034 passes in all&rdquo;" in html  # only quoted in the correction
    assert "by 4%" not in html and "+4%" not in html  # stated precisely: 3.9%, with its snapshots
    for fact in ("0.96", "93.5%", "1,682", "34,009 recorded", 'id="correction"', "up 3.9%", "retroactive_growth.csv", "Prediction, registered December 22, 2026", "March 31, 2028",
                 "https://ssd-api.jpl.nasa.gov/doc/cad.html", "https://cneos.jpl.nasa.gov/stats/",
                 "/images/field_note_01_close_approaches.png"):
        assert fact in html
    # ADR-008: no archive downloads. Published aggregates may be linked only from the public insights repository.
    assert not re.search(r'href="[^"]*(\.db|\.sqlite)|<a [^>]*\bdownload\b', html)
    for href in re.findall(r'href="([^"]*(?:\.csv|download)[^"]*)"', html):
        assert href.startswith('https://github.com/PSadasivam/romakon-insights/'), href


def test_chart_image_is_served(client):
    assert client.get("/images/field_note_01_close_approaches.png").status_code == 200


@pytest.mark.parametrize("path", ["/sitemap.xml", "/ai-index"])
def test_series_is_discoverable(client, path):
    assert NOTE in client.get(path).get_data(as_text=True)
