"""ROMAKON showcase page and the ADR-009 boundary: aggregates in public, internals private."""

import pathlib
import re
import subprocess

import pytest

import app as portal_app
from app import app

ROOT = pathlib.Path(__file__).resolve().parents[1]

HOLDINGS = {
    'records': 311531, 'last_refresh_utc': '2026-12-23T01:30:34Z',
    'datasets': [
        {'key': 'kp', 'title': 'Planetary geomagnetic activity (Kp index)', 'records': 277519,
         'first_utc': '1932-01-01T00:00:00Z', 'last_utc': '2026-12-22T18:00:00Z',
         'cadence': 'Updated every six hours; definitive values reconciled daily',
         'sources': [{'name': 'GFZ German Research Centre for Geosciences, Potsdam'}, {'name': 'NOAA Space Weather Prediction Center'}]},
        {'key': 'neo', 'title': 'Asteroid close approaches to Earth (within 0.05 au)', 'records': 34012,
         'first_utc': '1900-01-04T22:25:00Z', 'last_utc': '2026-12-23T11:21:00Z',
         'predicted': 21, 'predicted_through_utc': '2027-01-17T19:48:00Z',
         'cadence': 'Updated daily; fully refreshed monthly as orbits improve',
         'sources': [{'name': 'NASA/JPL Solar System Dynamics'}]},
    ],
}


class FakeRomakon:
    def holdings(self):
        return {**HOLDINGS, 'datasets': [dict(d) for d in HOLDINGS['datasets']]}


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["RATELIMIT_ENABLED"] = False
    with app.test_client() as client:
        yield client


def test_page_shows_live_holdings_and_credits(client, monkeypatch):
    monkeypatch.setattr(portal_app, '_romakon', lambda: FakeRomakon())
    html = client.get('/romakon').get_data(as_text=True)
    for text in ('ROMAKON<span class="tm">&trade;</span>', '311,531', '277,519', '34,012', '1932 to Dec 22, 2026',
                 '1900 to Dec 23, 2026', 'last refreshed Dec 23, 2026, 01:30 UTC', 'doi.org/10.5880/Kp.0001',
                 'CC BY 4.0', 'Romaka Siddh', 'href="/field-notes/better-at-looking"', 'Since 1932', 'Planned',
                 '+ 21 predicted, to Jan 17, 2027', 'id="counting"', '2026 XM12',
                 'id="reveals"', '31 &rarr; 143', '+3.9%', '932 &rarr; 968', 'href="/field-notes/past-still-changing"'):
        assert text in html


def test_page_tells_the_story_without_the_archive(client, monkeypatch):
    monkeypatch.setattr(portal_app, '_romakon', lambda: None)
    resp = client.get('/romakon')
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert '300,000+' in html and 'Why &ldquo;ROMAKON&rdquo;' in html and 'Live figures' not in html


def test_romakon_is_discoverable(client):
    assert 'href="/romakon"' in client.get('/').get_data(as_text=True)
    assert 'https://prabhusadasivam.com/romakon</loc>' in client.get('/sitemap.xml').get_data(as_text=True)


INTERNAL = re.compile(r'baseline_(kp_index|neo_close_approach|ingest_state|goes_xray|satellite_decay)|'
                      r'deep_space_research\.db|baseline_queries|miss_distance_lunar|DEEP_SPACE_DB')


def test_public_repository_never_names_archive_internals():
    """ADR-009: the archive's tables, files and paths stay in its private repository."""
    tracked = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    leaks = []
    for name in tracked:
        path = ROOT / name
        if path.suffix not in {'.py', '.html', '.md', '.txt', '.json', '.yml', '.yaml', '.conf', '.sh'} or path == pathlib.Path(__file__):
            continue
        for n, line in enumerate(path.read_text(encoding='utf-8', errors='ignore').splitlines(), 1):
            if INTERNAL.search(line):
                leaks.append(f'{name}:{n}')
    assert leaks == []


def test_insights_doi_is_cited(client, monkeypatch):
    monkeypatch.setattr(portal_app, '_romakon', lambda: None)
    assert 'https://doi.org/10.5281/zenodo.25577019' in client.get('/romakon').get_data(as_text=True)
    note = client.get('/field-notes/better-at-looking').get_data(as_text=True)
    assert 'https://doi.org/10.5281/zenodo.25577020' in note and 'https://doi.org/10.5281/zenodo.25577019' in note


def test_story_page_tells_the_founding_story(client):
    html = client.get('/romakon/story').get_data(as_text=True)
    for text in ('Why ROMAKON?', 'ROMAKA', 'ROH-mah-kon', 'Metonic cycle', 'Neugebauer', 'href="/mars"', 'href="/andromeda"'):
        assert text in html
    assert '505' not in html  # the Pancasiddhantika is dated to the sixth century, not a single year


def test_header_and_home_give_romakon_its_own_identity(client):
    html = client.get('/').get_data(as_text=True)
    bar = re.search(r'<header id="site-bar">(.*?)</header>', html, re.S)[1]
    assert 'href="/romakon"' in bar and 'ROMAKON<sup>&trade;</sup>' in bar
    band = re.search(r'<section class="romakon-band"(.*?)</section>', html, re.S)[1]
    for href in ('/romakon', '/romakon#insights', '/romakon#method', '/romakon/story'):
        assert f'href="{href}"' in band


@pytest.mark.parametrize("path", ["/", "/andromeda", "/field-notes/better-at-looking"])
def test_default_footer_states_licenses_accurately(client, path):
    footer = re.search(r'<footer id="site-footer">(.*?)</footer>', client.get(path).get_data(as_text=True), re.S)[1]
    assert 'All data used under public domain' not in footer and 'CC BY 4.0' in footer


def test_explore_paths_replace_the_brand_table(client, monkeypatch):
    monkeypatch.setattr(portal_app, '_romakon', lambda: None)
    html = client.get('/romakon').get_data(as_text=True)
    explore = re.search(r'<nav class="rk-explore"(.*?)</nav>', html, re.S)[1]
    assert re.findall(r'href="([^"]+)"', explore) == ['#inside', '#insights', '#predictions', '/romakon/story']
    assert 'ROMAKON Intelligence' not in html and 'The ROMAKON family' not in html
