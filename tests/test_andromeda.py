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
    assert "https://prabhusadasivam.com/andromeda/stress-tests</loc>" in sitemap
    assert "https://prabhusadasivam.com/andromeda/three-clocks</loc>" in sitemap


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
                                               ("/andromeda/stress-tests", 3, "/andromeda/three-clocks"),
                                               ("/andromeda/three-clocks", 4, "/andromeda/stress-tests"),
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
    assert "Stages 3 and 4, the model stress tests and the three-clock timeline, were completed" in html
    assert "Wempe &amp; Laporte (arXiv:2612.35499v1)" in html
    assert 'id="stage5-review"' in html and 'href="#later-measurements"' in html and "likely biased" in html
    later = json.loads(client.get("/images/andromeda_stage5_results.json").data)
    assert [row["key"] for row in later["rows"]] == ["primary_wempe_laporte", "sensitivity_wu_dr4"]
    section = re.search(r'<section id="later-measurements".*?</section>', html, re.S)[0]
    for row in later["rows"]:
        assert row["category"] == "unchanged" and not row["borderline"]
        tr = re.search(rf'<tr data-later="{row["key"]}".*?</tr>', section, re.S)[0]
        assert f'{row["percent"]:.2f}%' in tr and f'{row["map_prediction_percent"]:.1f}%' in tr
        assert abs(row["percent"] - row["map_prediction_percent"]) <= 2 * (
            row["map_prediction_se_percent"] ** 2 + row["percent"] * (100 - row["percent"]) / 10000) ** 0.5
    assert "0.00%" in section and later["protocol_issue"] in section
    home = client.get("/").get_data(as_text=True)
    assert f'90% &rarr; 0% &rarr; {round(later["rows"][0]["percent"])}%' in home
    assert len(re.findall(r'class="zoomable"', html)) == 3


def test_pericentre_comparison_includes_physical_times_and_finite_denominators(client):
    html = client.get("/andromeda/dr4-update").get_data(as_text=True)
    table = re.search(r'<table id="dr4-encounter">.*?</table>', html, re.S)[0]
    for expected in ("5.222 Gyr", "1.624 Gyr", "26.2 kpc", "696.76 kpc",
                     "85,400", "2.27 million", "9,952 / 10,000", "9,996 / 10,000",
                     "90.10%", "0.00%", ">48<", ">4<"):
        assert expected in table
    for expected in ("26.6-fold increase", "not a matched pair of trajectories",
                     "center reassignment", "Representative trajectory-level checks"):
        assert expected in html


@pytest.mark.parametrize("path", ["/andromeda", "/andromeda/forecast"])
def test_existing_pages_link_update_without_losing_reference(client, path):
    html = client.get(path).get_data(as_text=True)
    assert 'href="/andromeda/dr4-update"' in html
    assert "90.1%" in html
    if path.endswith("/forecast"):
        assert "below remains the original November 1 record" in html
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
    assert "Beyond Andromeda &mdash; The Discipline of Strategic Judgment</h1>" in html
    assert "taught me about evidence, engineering and leading for the long horizon" not in html
    assert '<time datetime="2026-12-20">December 20, 2026</time>' in html and "Revised <time" not in html
    assert "First published December 20, 2026; revised December 30, 2026" in html
    article = re.search(r'<article[^>]*id="essay-content"[^>]*>(.*?)</article>', html, re.S)[1]
    section_ids = re.findall(r'<section id="([^"]+)"', article)
    assert section_ids == [
        "introduction", "shared-purpose", "foundations", "responsibility-of-speed",
        "define-success", "second-team-test", "customer-discovery", "continuous-learning",
        "stress-testing", "time-horizons", "what-we-leave",
    ]
    for section_id in section_ids:
        assert f'href="#{section_id}"' in html
    numbered = re.findall(r'<h2 id="[^"]+">(\d)\. ', article)
    assert numbered == [str(n) for n in range(1, 10)]
    # Old fragment links keep landing in the matching place.
    for old in ("alignment", "challenge-success", "reproducibility", "customer-co-development",
                "leadership-culture", "leadership-paradox", "future-leaders"):
        assert f'<span class="fragment-alias" id="{old}"></span>' in article
    assert len(re.findall(r'<blockquote class="reflection">', article)) == 2
    assert article.index("Intellectual humility requires us") < article.index('id="shared-purpose"')
    perspective = re.search(r'<aside class="perspective".*?</aside>', html, re.S)[0]
    assert "My Perspective: Leadership Arc" in perspective and "the responsibility of stewardship" in perspective
    assert html.index('class="perspective"') < html.index('class="toc"')
    assert "Great leaders appreciate the foundations they inherit" in article
    assert "paired-table" not in article and "adoption-flow" not in article
    for expected in (
        "zero and 122 mergers", "cannot establish that the galaxies will never merge",
        "https://doi.org/10.1038/s41550-025-02563-1", "https://doi.org/10.3847/2041-8213/ae5799",
        "https://arxiv.org/abs/2612.04025", "https://arxiv.org/abs/2612.35499",
        'href="/andromeda"', 'href="/andromeda/forecast"', 'href="/andromeda/dr4-update"',
        'href="/andromeda/stress-tests"', 'href="/andromeda/three-clocks"',
        "Neither reanalysis has completed peer review",
        "<strong>the Second Team Test</strong>", "plant life on land",
        "the value of an early decision sometimes lies in the better decisions it makes possible",
    ):
        assert expected in article
    footer = re.search(r'<footer id="site-footer">.*?</footer>', html, re.S)[0]
    assert footer.count("do not represent my employer") == 1
    for excluded in ("BEGIN COPY", "END COPY", "Agent instructions", "Acceptance checklist", "Manuscript",
                     "Courage to Reconsider", "Seven lessons", "seven lessons", "Spec Kit", "spec-kit",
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
    assert metadata["dateModified"] >= metadata["datePublished"]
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
    for path in ("/andromeda/dr4-update", "/andromeda/stress-tests", "/andromeda/three-clocks",
                 "/andromeda", "/voyager-story", "/#pdsl"):
        assert f'href="{path}"' in html
    assert client.get("/leadership").status_code == 404


@pytest.mark.parametrize("route, current", [
    ("/andromeda", "/andromeda"),
    ("/andromeda/forecast", "/andromeda/forecast"),
    ("/andromeda/stress-tests", "/andromeda/stress-tests"),
    ("/andromeda/three-clocks", "/andromeda/three-clocks"),
    ("/andromeda/dr4-update", "/andromeda/dr4-update"),
    ("/andromeda/leadership", "/andromeda/leadership"),
])
def test_andromeda_section_nav_marks_current_page(client, route, current):
    html = client.get(route).get_data(as_text=True)
    nav = re.search(r'<nav class="andromeda-nav"[^>]*>(.*?)</nav>', html, re.S)[1]
    assert re.findall(r'href="([^"]+)"[^>]*aria-current="page"', nav) == [current]
    assert 'class="dr-subnav"' not in html and 'class="breadcrumb"' not in html
    for stage_url in ("/andromeda/stress-tests", "/andromeda/three-clocks"):
        assert f'href="{stage_url}"' in nav


def _snapshot(client, name):
    response = client.get(f"/images/andromeda_{name}_results.json")
    assert response.status_code == 200
    return json.loads(response.data)


def test_stress_test_page_reports_attribution_failures_and_nulls_from_snapshot(client):
    response = client.get("/andromeda/stress-tests")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    data = _snapshot(client, "stage3")
    fac = data["factorial"]
    assert fac["corners_exact"]["factorial_A0B0C0"]["merge_time_MW-M31"] is True
    assert fac["corners_exact"]["factorial_A1B1C1"]["merge_time_MW-M31"] is True
    assert abs(sum(fac["shapley"][f]["pp"] for f in "ABC") - fac["total"]["pp"]) < 1e-9
    assert f'{fac["shapley"]["A"]["pp"]:+.1f} points' in html
    for key, cell in fac["cells"].items():
        row = re.search(rf'<tr data-cell="{key}">.*?</tr>', html, re.S)[0]
        assert f'{100 * cell["fraction"]:.2f}%' in row
    assert data["definition"]["diagonal_exact"] and data["definition"]["gates_passed"]
    assert data["validation"]["gravity_only"]["passed"] is False
    assert f'{100 * data["sawala_50000"]["fraction"]:.2f}%' in html
    figure2 = data["sawala_figure2"]["figure2_systems"]
    assert len(figure2) == 4 and all(row["within_two_combined_se"] for row in figure2)
    table = re.search(r'<table id="sawala-figure2">.*?</table>', html, re.S)[0]
    for row in figure2:
        assert f'{100 * row["fraction"]:.2f}%' in table
    assert "do not claim to reproduce" not in html
    for expected in ("Independent research", "not specialist-reviewed", "We report what failed",
                     "A correction to our own correction", "That comparison was wrong",
                     "registered publicly before they ran", "https://github.com/PSadasivam/andromeda-research/issues/7",
                     f'/blob/{data["results_commit"]}/docs/stage3-completion.md'):
        assert expected in html


def test_three_clocks_page_labels_evidence_and_matches_snapshot(client):
    response = client.get("/andromeda/three-clocks")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    data = _snapshot(client, "stage4")
    assert data["primary_anchor"] == "meteoritic" and data["solar"]["present_sun"]["passed"]
    ep = data["solar"]["epochs"]["meteoritic"]
    table = re.search(r'<table id="solar-epochs">.*?</table>', html, re.S)[0]
    for key in ("terminal_main_sequence", "rgb_tip", "white_dwarf_cooling_start"):
        assert f'{ep[key]["gyr_from_present"]:.2f}' in table
    for label in ("calculated", "literature-derived", "illustrative"):
        assert f'<span class="evidence-label">{label}</span>' in html
    for expected in ("not a coupled simulation", "a reader, November 1, 2026",
                     "not redistributed here", "Not verified in our audit",
                     "The Sun&rsquo;s own evolution, not Andromeda, decides Earth&rsquo;s fate"):
        assert expected in html


@pytest.mark.parametrize("name", ["andromeda_three_clocks.png", "andromeda_three_clocks_large.png",
                                  "andromeda_stage3_attribution.png", "andromeda_stage3_attribution_large.png"])
def test_stage3_4_generated_charts_are_served(client, name):
    response = client.get(f"/images/{name}")
    assert response.status_code == 200
    assert response.data.startswith(b"\x89PNG\r\n\x1a\n")
