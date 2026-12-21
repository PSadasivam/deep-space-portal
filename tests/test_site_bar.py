"""Tests for the shared site bar and footer rendered on every page."""

import re

import pytest

from app import app

SECTIONS = {
    "/": None,
    "/facts": "Voyager 1", "/trajectory": "Voyager 1", "/plasma": "Voyager 1", "/density": "Voyager 1",
    "/dashboard": "Voyager 1", "/voyager-story": "Voyager 1", "/voyager-light-day": "Voyager 1",
    "/space-intelligence": "Space Intelligence", "/orbital-density": "Space Intelligence",
    "/live-orbit": "Space Intelligence",
    "/andromeda": "Research", "/andromeda/forecast": "Research", "/andromeda/dr4-update": "Research",
    "/atlas": "Research", "/blackhole": "Research", "/mars": "Research",
    "/andromeda/leadership": "Leadership",
    "/architecture": None,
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
