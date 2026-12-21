"""Tests for the /andromeda Deep Research page."""

import re
import json
from html.parser import HTMLParser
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


def test_leadership_article_contains_essay_not_implementation_brief(client):
    response = client.get("/andromeda/leadership")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert len(re.findall(r"<h1\b", html)) == 1
    article = re.search(r'<article[^>]*id="essay-content"[^>]*>(.*?)</article>', html, re.S)[1]
    section_ids = re.findall(r'<section id="([^"]+)"', article)
    assert section_ids == [
        "introduction", "alignment", "challenge-success", "responsibility-of-speed",
        "define-success", "reproducibility", "customer-co-development",
        "leadership-culture", "leadership-paradox", "future-leaders",
    ]
    for section_id in section_ids:
        assert f'href="#{section_id}"' in html
    assert len(re.findall(r'<blockquote class="reflection">', article)) == 10
    assert article.count('<table class="paired-table">') == 2
    assert article.index("For nearly two decades") < article.index("In November 2026")
    for expected in (
        "from waterfall to agile delivery", "automated testing and shared enterprise libraries",
        "https://spring.io/projects/spring-framework", "open-source ecosystem",
        "https://github.com/awslabs/aidlc-workflows", "AWS AI-DLC extension",
        "remain accountable for their intent, quality and customer outcomes",
        "zero and 122 events", "cannot establish that the galaxies will never merge",
        "not that the original forecast was disproven",
        "after the measurements were public and before running the new simulations",
        "As execution accelerates, incorrect assumptions can propagate further",
        "The Second Team Test: reproducibility at enterprise scale",
        "The first team demonstrates feasibility. The second team exposes what the organization has yet to institutionalize.",
        "In an AI-SDLC transformation",
        "not proof of enterprise readiness",
        "Independent validation feeds back to Product and Engineering partnership",
        "Scale and adoption feeds back to customer discovery and co-design",
        "do not represent the views of my employer",
    ):
        assert expected in article
    for excluded in ("BEGIN COPY", "END COPY", "Agent instructions", "Acceptance checklist",
                     "exponentially faster", 'href="/leadership"', "The Voyager Story: A Whisper From the Edge</h1>"):
        assert excluded not in html


def test_leadership_metadata_and_reading_time_use_only_rendered_essay(client):
    class Text(HTMLParser):
        def __init__(self):
            super().__init__()
            self.parts = []

        def handle_data(self, data):
            self.parts.append(data)

    html = client.get("/andromeda/leadership").get_data(as_text=True)
    article = re.search(r'<article[^>]*id="essay-content"[^>]*>(.*?)</article>', html, re.S)[1]
    parser = Text()
    parser.feed(article)
    words = len(" ".join(parser.parts).split())
    metadata = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)[1])
    assert metadata["wordCount"] == words
    assert f"{(words + 199) // 200} min read" in html
    assert metadata["genre"] == "Personal commentary"
    canonical = "https://prabhusadasivam.com/andromeda/leadership"
    assert metadata["url"] == metadata["mainEntityOfPage"] == canonical
    assert f'<link rel="canonical" href="{canonical}">' in html
    assert f'datetime="{metadata["datePublished"]}"' in html
    assert metadata["image"]["creditText"] == "Prabhu's Deep Space Labs"


def test_research_context_and_editorial_summary_preserve_evidence_order(client):
    html = client.get("/andromeda/dr4-update").get_data(as_text=True)
    positions = [html.index(text) for text in (
        "<h2>What the computational checks establish", 'id="forecast-context"',
        'id="verify"', "<h2>Open evidence and reproducibility",
        'id="leadership-insights"', "The research in five stages",
    )]
    assert positions == sorted(positions)
    for expected in ("https://arxiv.org/abs/2612.10982v2", "94.3%", "10 billion years",
                     "https://arxiv.org/abs/2612.04025v1", "9.77792221-billion-year",
                     "which measurement best represents", "original M33 inputs",
                     'href="/andromeda/leadership"', 'href="#results">Return',
                     "not scientific conclusions"):
        assert expected in html
    assert '<link rel="canonical" href="https://prabhusadasivam.com/andromeda/dr4-update">' in html


def test_leadership_discoverability_and_related_reading(client):
    assert "/andromeda/leadership</loc>" in client.get("/sitemap.xml").get_data(as_text=True)
    index = client.get("/ai-index").get_data(as_text=True)
    assert 'href="/andromeda/leadership"' in index
    assert "Personal Commentary" in index
    robots = client.get("/robots.txt").get_data(as_text=True)
    assert "Disallow: /api/" in robots and "Disallow: /andromeda" not in robots
    html = client.get("/andromeda/leadership").get_data(as_text=True)
    for path in ("/andromeda/dr4-update", "/andromeda", "/voyager-story", "/#pdsl"):
        assert f'href="{path}"' in html
    assert client.get("/leadership").status_code == 404


@pytest.mark.parametrize("route, current", [
    ("/andromeda", "/andromeda"),
    ("/andromeda/forecast", "/andromeda/forecast"),
    ("/andromeda/dr4-update", "/andromeda/dr4-update"),
    ("/andromeda/leadership", "/andromeda/leadership"),
])
def test_andromeda_section_nav_marks_current_page(client, route, current):
    html = client.get(route).get_data(as_text=True)
    nav = re.search(r'<nav class="andromeda-nav"[^>]*>(.*?)</nav>', html, re.S)[1]
    assert re.findall(r'href="([^"]+)"[^>]*aria-current="page"', nav) == [current]
    assert 'class="dr-subnav"' not in html and 'class="breadcrumb"' not in html
    for pending in ("Stress-test", "Consequences"):
        item = re.search(r'<li>((?:(?!</li>).)*' + pending + r'.*?)</li>', nav, re.S)[1]
        assert "href=" not in item


@pytest.mark.parametrize("template", sorted(p.name for p in TEMPLATES.glob("*.html")
                                            if 'href="/mars">Mars (1993)' in p.read_text(encoding="utf-8")
                                            or 'href="/mars" class="active">Mars (1993)' in p.read_text(encoding="utf-8")))
def test_every_deep_research_menu_lists_andromeda(template):
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    mars_links = len(re.findall(r'href="/mars"[^>]*>Mars \(1993\)', text))
    assert len(re.findall(r'href="/andromeda"', text)) >= mars_links
