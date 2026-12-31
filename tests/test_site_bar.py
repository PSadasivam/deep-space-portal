"""Tests for the shared site bar and footer rendered on every page."""

import re

import pytest

from app import app

SECTIONS = {
    "/": None,
    "/voyager": "Voyager 1", "/voyager/trajectory": "Voyager 1", "/voyager/plasma": "Voyager 1",
    "/voyager/magnetic-field": "Voyager 1", "/voyager-story": "Voyager 1", "/voyager-light-day": "Voyager 1",
    "/near-earth": "Near-Earth Space", "/near-earth/orbital-density": "Near-Earth Space",
    "/near-earth/live-orbit": "Near-Earth Space",
    "/andromeda": "Research", "/andromeda/forecast": "Research", "/andromeda/dr4-update": "Research",
    "/atlas": "Research", "/blackhole": "Research", "/mars": "Research",
    "/field-notes": "ROMAKON", "/field-notes/better-at-looking": "ROMAKON", "/romakon": "ROMAKON",
    "/romakon/story": "ROMAKON",
    "/andromeda/leadership": "Leadership",
    "/architecture": None,
    "/contact": None,
}


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["RATELIMIT_ENABLED"] = False
    with app.test_client() as client:
        yield client


@pytest.mark.parametrize("path, section", SECTIONS.items())
def test_every_page_uses_shared_site_bar_and_footer(client, path, section):
    html = client.get(path).get_data(as_text=True)
    assert html.count('<header id="site-bar">') == 1
    assert html.count('<footer id="site-footer">') == 1
    footer = re.search(r'<footer id="site-footer">(.*?)</footer>', html, re.S)[1]
    assert footer.count("Views are my own and do not represent my employer.") == 1
    assert 'class="main-nav"' not in html and "nav-group" not in html

    bar = re.search(r'<header id="site-bar">(.*?)</header>', html, re.S)[1]
    current = re.findall(r'class="is-current"[^>]*>(?:<summary>)?([^<]+)<', bar)
    assert current == ([section] if section else [])
    marked = re.findall(r'href="([^"]+)" aria-current="page"', bar)
    assert marked == ([path] if f'href="{path}"' in bar and path != "/" else [])

    research = re.search(r'<summary>Research</summary>(.*?)</div>', bar, re.S)[1]
    assert re.findall(r'href="([^"]+)"', research)[0] == "/andromeda"
    voyager = re.search(r'<summary>Voyager 1</summary>(.*?)</div>', bar, re.S)[1]
    assert 'href="/voyager-light-day"' in voyager


@pytest.mark.parametrize("old, new", [
    ("/facts", "/voyager"), ("/trajectory", "/voyager/trajectory"), ("/plasma", "/voyager/plasma"),
    ("/plasma-waves", "/voyager/plasma"), ("/density", "/voyager/plasma#density"),
    ("/dashboard", "/voyager/magnetic-field"),
    ("/space-intelligence", "/near-earth"), ("/orbital-density", "/near-earth/orbital-density"),
    ("/live-orbit", "/near-earth/live-orbit"),
])
def test_renamed_addresses_redirect_permanently(client, old, new):
    resp = client.get(old)
    assert resp.status_code == 301
    assert resp.headers["Location"] == new


@pytest.mark.parametrize("path", ["/voyager", "/voyager/trajectory", "/voyager/plasma",
                                  "/voyager/magnetic-field", "/voyager-story", "/voyager-light-day"])
def test_voyager_section_nav_marks_current_page(client, path):
    html = client.get(path).get_data(as_text=True)
    nav = re.search(r'<nav class="voyager-nav"[^>]*>(.*?)</nav>', html, re.S)[1]
    assert re.findall(r'href="([^"]+)"[^>]*aria-current="page"', nav) == [path]
    assert 'class="v1-subnav"' not in html


def test_trajectory_timeline_renders_without_javascript(client):
    """The milestone journey is server-rendered and ends at the shared model's distance today."""
    from app import voyager1_distance_au
    html = client.get("/voyager/trajectory").get_data(as_text=True)
    journey = re.search(r'<section class="journey".*?</section>', html, re.S)[0]
    for milestone in ("Launch", "Saturn and Titan", "Farthest human-made object", "Heliopause", "One light-day", "Still talking"):
        assert f"<h3>{milestone}</h3>" in journey
    assert f"{round(voyager1_distance_au(), 1):g} AU" in journey
    assert 'id="timeline"' not in html


def test_magnetic_field_page_compares_field_strengths(client):
    html = client.get("/voyager/magnetic-field").get_data(as_text=True)
    ladder = re.search(r'<ul class="ladder" id="ladder">(.*?)</ul>', html, re.S)[1]
    assert ladder.count('class="ladder-row is-voyager"') == 1
    for name in ("Earth&rsquo;s surface", "Fridge magnet", "MRI scanner", "Magnetar"):
        assert f'data-name="{name}"' in ladder
    assert 'id="position-plot"' not in html and "/api/position" not in html


@pytest.mark.parametrize("path", ["/voyager", "/voyager/trajectory", "/voyager/magnetic-field", "/voyager/plasma",
                                  "/voyager-light-day", "/voyager-story"])
def test_voyager_data_pages_follow_editorial_system(client, path):
    """ADR-006: shared theme and section bar on every Voyager page; provenance badge on data pages."""
    html = client.get(path).get_data(as_text=True)
    assert "body .header h1 { margin-bottom: 10px; background: none;" in html  # _editorial_theme.html
    assert '<nav class="voyager-nav"' in html
    if path.startswith("/voyager/"):
        assert "window.renderDataBadge" in html


def test_leadership_essay_keeps_its_own_design(client):
    html = client.get("/andromeda/leadership").get_data(as_text=True)
    assert "body .header h1 { margin-bottom: 10px; background: none;" not in html
