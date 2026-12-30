"""Tests for the dynamic /facts page.

Covers:
  * voyager1_position_model.voyager1_distance_au — shared synthetic model
  * _voyager1_live_stats — derived storytelling values
  * /facts route — renders, contains dynamic values, no stale strings

See docs/facts-dynamic-ticket.md for the validation-cadence rationale.
"""
import datetime
import json
import os
import re
from pathlib import Path

import pytest

from app import (
    _voyager1_live_stats,
    _voyager1_live_stats_cached,
    app,
)
from voyager1_position_model import (
    HELIOPAUSE_AU,
    HELIOPAUSE_DATE,
    RATE_AU_PER_YR,
    VOYAGER1_LAUNCH,
    voyager1_distance_au,
)


# ---------------------------------------------------------------------------
# voyager1_distance_au — bound check (ADR validation-cadence layer 1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("year", [2025, 2026, 2030, 2035])
def test_distance_within_sanity_envelope(year):
    """Sanity envelope: any date 2025-2035 should yield 150 <= AU <= 250.

    Catches code regressions (e.g. someone flips a sign on the rate).
    """
    d = voyager1_distance_au(datetime.date(year, 6, 15))
    assert 150.0 <= d <= 250.0, f"Distance {d} AU at {year} outside sanity envelope"


def test_distance_at_heliopause_anchor():
    """At the anchor date, distance equals the anchor value exactly."""
    assert voyager1_distance_au(HELIOPAUSE_DATE) == pytest.approx(HELIOPAUSE_AU)


def test_distance_grows_linearly_with_time():
    """Distance must grow at RATE_AU_PER_YR over a multi-year span."""
    d_start = voyager1_distance_au(datetime.date(2025, 1, 1))
    d_end = voyager1_distance_au(datetime.date(2030, 1, 1))
    delta = d_end - d_start
    expected = RATE_AU_PER_YR * 5.0
    assert delta == pytest.approx(expected, rel=1e-3)


def test_distance_before_anchor_clamps_to_anchor():
    """Dates before heliopause crossing return the anchor (no negative drift)."""
    pre = voyager1_distance_au(datetime.date(2000, 1, 1))
    assert pre == HELIOPAUSE_AU


# ---------------------------------------------------------------------------
# _voyager1_live_stats — derived values
# ---------------------------------------------------------------------------

def test_live_stats_shape_and_types():
    stats = _voyager1_live_stats(datetime.date(2026, 5, 12))
    expected_keys = {
        'distance_au', 'distance_km_billions', 'distance_miles_billions',
        'light_time_one_way_hours', 'light_time_round_trip_hours',
        'mission_age_years', 'mission_age_months', 'mission_age_days', 'mission_days', 'as_of_utc',
    }
    assert set(stats.keys()) == expected_keys
    assert isinstance(stats['distance_au'], float)
    assert isinstance(stats['mission_age_years'], int)
    assert isinstance(stats['as_of_utc'], str)


def test_mission_age_matches_launch_date():
    """For a known date, mission age in whole years must match the launch."""
    today = datetime.date(2026, 9, 5)  # Exactly 49 years after launch
    stats = _voyager1_live_stats(today)
    assert stats['mission_age_years'] == 49
    # Day before the anniversary: still 48 whole years
    stats_day_before = _voyager1_live_stats(datetime.date(2026, 9, 4))
    assert stats_day_before['mission_age_years'] == 48


def test_round_trip_is_twice_one_way():
    stats = _voyager1_live_stats(datetime.date(2026, 5, 12))
    # Rounded values may differ by 0.1 due to independent rounding; verify
    # the underlying relationship rather than exact equality.
    assert abs(stats['light_time_round_trip_hours']
               - 2 * stats['light_time_one_way_hours']) <= 0.1


def test_distance_units_internally_consistent():
    """km and miles must be derived from the same AU value."""
    stats = _voyager1_live_stats(datetime.date(2026, 5, 12))
    # miles = km * 0.621371 (allow rounding slack of 0.2 billion)
    derived_miles = stats['distance_km_billions'] * 0.621371
    assert abs(derived_miles - stats['distance_miles_billions']) < 0.2


def test_launch_date_is_canonical():
    """Guard against accidental edit of the launch constant."""
    assert VOYAGER1_LAUNCH == datetime.date(1977, 9, 5)


# ---------------------------------------------------------------------------
# Caching
# ---------------------------------------------------------------------------

def test_cached_returns_same_object_for_same_day():
    a = _voyager1_live_stats_cached('2026-05-12')
    b = _voyager1_live_stats_cached('2026-05-12')
    assert a is b


# ---------------------------------------------------------------------------
# /facts route smoke + stale-string guard
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def test_facts_route_returns_200(client):
    resp = client.get('/voyager')
    assert resp.status_code == 200
    assert b'Voyager 1' in resp.data


def test_facts_route_renders_dynamic_distance(client):
    """Page body must contain the computed AU value, not a hard-coded one."""
    resp = client.get('/voyager')
    today = datetime.datetime.now(datetime.timezone.utc).date()
    expected_au = round(voyager1_distance_au(today), 1)
    assert f'{expected_au} AU'.encode() in resp.data


def test_facts_route_has_no_stale_refresh_string(client):
    """The hard-coded 'April 2026' staleness must be gone."""
    resp = client.get('/voyager')
    assert b'April 2026' not in resp.data
    assert b'Last refreshed' not in resp.data  # replaced with "As of"


def test_facts_route_carries_honesty_footer(client):
    """Per acceptance criteria: footer must disclose the synthetic model."""
    resp = client.get('/voyager')
    assert b'calibrated linear model' in resp.data
    assert b'JPL Horizons' in resp.data


# ---------------------------------------------------------------------------
# / (home) — same shared model, no inline JS constants (ADR-002)
# ---------------------------------------------------------------------------

def test_home_route_renders_dynamic_distance(client):
    """Home page must render the same distance as /facts (one model, one number)."""
    today = datetime.datetime.now(datetime.timezone.utc).date()
    expected_km_billions = _voyager1_live_stats(today)['distance_km_billions']
    resp = client.get('/')
    # Render uses &nbsp; between value and 'billion' — match the bare number.
    assert f'{expected_km_billions}'.encode() in resp.data
    assert b'billion kilometers' in resp.data


def test_home_no_inline_voyager_constants(client):
    """Regression guard: the old JS position model must not return."""
    resp = client.get('/')
    assert b'refAU = 163' not in resp.data
    assert b'voyager-distance' not in resp.data
    assert b'auPerYear' not in resp.data


def test_home_voyager_story_card_dynamic_age(client):
    """The homepage signals strip must show the dynamic mission age, not a hard-coded '49'."""
    today = datetime.datetime.now(datetime.timezone.utc).date()
    expected_years = _voyager1_live_stats(today)['mission_age_years']
    resp = client.get('/')
    assert f'transmitting for {expected_years} years'.encode() in resp.data


# ---------------------------------------------------------------------------
# Home — Leadership Philosophy voice integrity (issue #15)
# Preserve the signature phrases as the narrative evolves to agentic engineering.
# ---------------------------------------------------------------------------

def test_home_preserves_signature_phrases(client):
    """Voice regression guard for the leadership section."""
    resp = client.get('/')
    body = resp.data
    must_preserve = [
        b'engineered for a future no one could fully predict',
        b'the how becomes reactive',
        b'compounding investments',
        b'That is who I am',
        b'scientist-leader',
    ]
    for phrase in must_preserve:
        assert phrase in body, f'Signature phrase lost from home leadership section: {phrase!r}'


def test_home_leadership_section_is_tightened(client):
    """The editorial pass removed the old bullet list and the bridge paragraphs.
    If they reappear, the section is drifting back toward 13 paragraphs."""
    resp = client.get('/')
    body = resp.data
    must_be_absent = [
        # Bullet list shape — folded into prose.
        b'It is how one-platform visions are shaped.',
        b'It is how complex portfolios are simplified.',
        # Pure-bridge / setup sentences that were absorbed into stronger paragraphs.
        b'What fascinates me is not just the distance, but the design philosophy behind it.',
        b'That mindset has fundamentally shaped who I am as a technology leader.',
        # The old typo'd setup line ("insights:" plural).
        b'Voyager offers a simple but enduring leadership insights',
    ]
    for phrase in must_be_absent:
        assert phrase not in body, f'Old diluted phrasing returned to home leadership section: {phrase!r}'


def _home_full_story(html):
    return re.search(r'<details\b[^>]*\bid="pdsl"[^>]*>(.*?)</details>', html, re.DOTALL)[1]


def test_home_leadership_connects_agentic_engineering_to_first_principles(client):
    story = _home_full_story(client.get('/').get_data(as_text=True))
    leadership = story[story.index('id="leadership"'):]
    for phrase in (
        "Agentic ideation and engineering",
        "Spec-driven development",
        "AI-enabled software development lifecycle (AI-SDLC)",
        "A specification is not proof of correctness",
        "inventor when imagining possibilities",
        "scientist when testing explanations",
        "engineer when understanding trade-offs",
        "doer when turning an idea into something real",
        "not owning every decision",
        "design tests that could prove us wrong",
        "accountability for its consequences",
    ):
        assert phrase in leadership
    assert "And finally, Voyager offers one enduring leadership insight." not in leadership


# ---------------------------------------------------------------------------
# Home — Card sections removed, replaced with "Where to Next" block (issue #18)
# ---------------------------------------------------------------------------

def test_home_card_sections_removed(client):
    """The three sitemap-style card grids are gone (Voyager / 3I-ATLAS / Black Hole)."""
    body = client.get('/').data
    must_be_absent = [
        b'Voyager 1: Deep Space Analysis',
        b'3I/ATLAS: Interstellar Comet Research',
        b'Black Hole Cosmology: Scientific Paper',
    ]
    for phrase in must_be_absent:
        assert phrase not in body, f'Card section heading returned to home: {phrase!r}'


def test_home_research_grid_links_every_programme(client):
    """The research grid replaces the Where-to-Next block as the curated entry point."""
    html = client.get('/').get_data(as_text=True)
    research = re.search(r'<section\b[^>]*\bid="research"[^>]*>(.*?)</section>', html, re.DOTALL)[1]
    for path in ('/andromeda', '/voyager', '/atlas', '/near-earth', '/blackhole', '/mars'):
        assert f'href="{path}"' in research, f'Research entry point missing: {path}'
    assert 'Hypothesis' in research


def test_home_research_narrative_spans_projects(client):
    narrative = _home_full_story(client.get('/').get_data(as_text=True))
    for path in ("/atlas", "/near-earth", "/andromeda", "/blackhole"):
        assert f'href="{path}"' in narrative
    for phrase in (
        "The research platform began with NASA's",
        "what evidence would change my own",
        "clearly distinguished from established observations",
        "revise conclusions when the evidence changes",
        "Leaders who can interpret signals",
    ):
        assert phrase in narrative


def test_home_leads_with_research_then_scientist_leader(client):
    html = client.get('/').get_data(as_text=True)
    hero = re.search(r'<section\b[^>]*\bid="top"[^>]*>(.*?)</section>', html, re.DOTALL)[1]
    assert '<h1' in hero and 'href="#research"' in hero and 'href="/andromeda/dr4-update"' in hero
    assert 'profile' not in hero and 'cta-group' not in hero
    order = ['id="top"', 'id="research"', 'id="scientist-leader"', 'id="leadership-insights"']
    positions = [html.index(marker) for marker in order]
    assert positions == sorted(positions)
    leader = re.search(r'<section\b[^>]*\bid="scientist-leader"[^>]*>(.*?)</section>', html, re.DOTALL)[1]
    assert "Think like a scientist. Build like an engineer. Lead with conviction. Evolve with evidence." in leader
    assert "Science has shaped the way I think. It continues to shape the way I lead." in leader
    assert 'href="/andromeda/leadership"' in leader
    for principle in ("Disciplined analysis", "Lifelong curiosity", "Long-horizon thinking"):
        assert principle in leader
    insights = re.search(r'<section\b[^>]*\bid="leadership-insights"[^>]*>(.*?)</section>', html, re.DOTALL)[1]
    for route in ("/andromeda/leadership", "/voyager-story"):
        assert f'href="{route}"' in insights
        assert client.get(route).status_code == 200
    assert "not scientific conclusions" in insights
    assert "Nine reflections on strategic judgment" in insights and "Read Beyond Andromeda" in insights
    assert 'href="/leadership"' not in html


def test_home_hero_gallery_credits_every_image(client):
    html = client.get('/').get_data(as_text=True)
    hero = re.search(r'<section\b[^>]*\bid="top"[^>]*>(.*?)</section>', html, re.DOTALL)[1]
    slides = re.findall(r'data-bg="/images/([^"]+)"', hero)
    assert slides[0] == 'hero_andromeda_tracks.jpg'
    credits = re.findall(r'<p class="hero-credit"[^>]*>(.*?)</p>', hero, re.DOTALL)
    dots = re.findall(r'class="hero-dot"', hero)
    assert len(slides) == len(credits) == len(dots) >= 5
    images = Path(__file__).resolve().parents[1] / 'Images'
    for name in slides:
        assert (images / name).is_file(), name
    assert 'NASA, ESA, B. Williams (University of Washington)' in hero
    assert 'href="https://creativecommons.org/licenses/by/4.0/"' in hero
    assert hero.count('NASA/JPL-Caltech') >= 2
    rows = json.loads((images / 'andromeda_dr4_results.json').read_text(encoding='utf-8'))['rows']
    assert f"{round(rows[0]['percent'])}% &rarr; {round(rows[1]['percent'])}%" in html


# ---------------------------------------------------------------------------
# /atlas — post-publication update section + Leadership Insight voice guard
# (3I-ATLAS-research issue #2). The audit section makes an editorial claim
# about how the portal earns trust. Losing the signature phrase silently
# would erase the rule it is built around.
# ---------------------------------------------------------------------------

def test_atlas_post_publication_section_present(client):
    """The 2025-2026 post-publication synthesis must be live on /atlas."""
    body = client.get('/atlas').data
    must_have = [
        b'Observations Since Publication',
        b'1I/&lsquo;Oumuamua',
        b'2I/Borisov',
        b'3I/ATLAS',
        b'What the news got wrong',
        b'3i_dh_ratio_comparison.png',
    ]
    for phrase in must_have:
        assert phrase in body, f'Post-publication section missing element on /atlas: {phrase!r}'


def test_atlas_audit_carries_primary_sources(client):
    """Every audit verdict must be traceable to a primary arXiv source."""
    body = client.get('/atlas').data
    # Verdicts present
    for verdict in (b'Confirmed', b'Unsupported', b'Wrong'):
        assert verdict in body, f'Audit verdict missing on /atlas: {verdict!r}'
    # Primary-source citations present (at least one arXiv ID from each audited claim cluster)
    for arxiv_id in (b'2603.20460', b'2605.07652', b'2603.07187', b'2603.00782', b'2512.19763'):
        assert arxiv_id in body, f'Primary-source citation missing on /atlas: {arxiv_id!r}'


def test_atlas_preserves_leadership_insight_phrase(client):
    """Voice regression guard for the Leadership Insight on /atlas.

    The exact phrase 'Credibility is what you decline to publish.' is the
    editorial rule the post-publication audit is built around. If it is
    rephrased, softened, or removed, the rule disappears with it.
    """
    body = client.get('/atlas').data
    assert b'Credibility is what you decline to publish.' in body, (
        'Signature Leadership Insight phrase lost from /atlas.'
    )




@pytest.mark.parametrize("today, expected", [
    (datetime.date(2026, 12, 21), (49, 3, 16)),
    (datetime.date(2026, 12, 4), (49, 2, 29)),
    (datetime.date(2027, 9, 5), (50, 0, 0)),
])
def test_mission_age_is_calendar_exact(today, expected):
    stats = _voyager1_live_stats(today)
    assert (stats['mission_age_years'], stats['mission_age_months'], stats['mission_age_days']) == expected


# ---------------------------------------------------------------------------
# Homepage near-Earth figure
# ---------------------------------------------------------------------------

def test_near_earth_summary_reports_count_and_closest(client, monkeypatch, tmp_path):
    import app as portal_app
    monkeypatch.setattr(portal_app, '_NEO_SNAPSHOT_PATH', str(tmp_path / 'neo.json'))
    neos = [
        {'name': '(2026 XA)', 'is_hazardous': False, 'miss_lunar': '3.46'},
        {'name': '(2019 YB)', 'is_hazardous': True, 'miss_lunar': '41.20'},
    ]
    monkeypatch.setattr(portal_app, '_fetch_neo_data', lambda: neos)
    body = client.get('/api/near-earth-summary').get_json()
    assert (body['count'], body['hazardous'], body['closest_name'], body['closest_lunar'], body['stale']) == \
        (2, 1, '(2026 XA)', 3.5, False)
    assert (tmp_path / 'neo.json').exists()


def test_near_earth_summary_falls_back_to_last_good_figure(client, monkeypatch, tmp_path):
    import app as portal_app
    monkeypatch.setattr(portal_app, '_NEO_SNAPSHOT_PATH', str(tmp_path / 'neo.json'))
    monkeypatch.setattr(portal_app, '_fetch_neo_data',
                        lambda: [{'name': '(2026 XA)', 'is_hazardous': False, 'miss_lunar': '3.46'}])
    client.get('/api/near-earth-summary')
    monkeypatch.setattr(portal_app, '_fetch_neo_data', lambda: [])
    body = client.get('/api/near-earth-summary').get_json()
    assert body['count'] == 1 and body['stale'] is True
    assert '>1</span><small>this week</small>' in client.get('/').get_data(as_text=True)


def test_near_earth_summary_unavailable_returns_503(client, monkeypatch, tmp_path):
    import app as portal_app
    monkeypatch.setattr(portal_app, '_NEO_SNAPSHOT_PATH', str(tmp_path / 'missing.json'))
    monkeypatch.setattr(portal_app, '_fetch_neo_data', lambda: [])
    assert client.get('/api/near-earth-summary').status_code == 503
    assert 'data-neo="value" hidden' in client.get('/').get_data(as_text=True)


# ---------------------------------------------------------------------------
# Historical baselines freshness (/api/status)
# ---------------------------------------------------------------------------

class FakeRomakon:
    """Stands in for the private archive interface (ADR-009): same contract, no schema."""

    def __init__(self, freshness=(), kp=(), neo=()):
        self._freshness, self._kp, self._neo = list(freshness), list(kp), list(neo)

    def available(self):
        return True

    def freshness(self):
        return self._freshness

    def summary(self, dataset):
        rows = [r for r in getattr(self, '_' + dataset) if r[0] <= '2026']
        return {'count': len(rows), 'first_utc': min(r[0] for r in rows), 'last_utc': max(r[0] for r in rows)}

    def percentile(self, dataset, value):  # share of past records strictly less extreme
        vals = [v for ts, v in getattr(self, '_' + dataset) if ts <= '2026']
        less = [v for v in vals if (v < value if dataset == 'kp' else v > value)]
        return 100.0 * len(less) / len(vals)


def test_status_reports_baseline_freshness(client, monkeypatch):
    import app as portal_app
    now = datetime.datetime.now(datetime.timezone.utc)
    iso = lambda dt: dt.strftime('%Y-%m-%dT%H:%M:%SZ')  # noqa: E731
    fake = FakeRomakon(freshness=[
        {'source': 'kp', 'last_ingested_utc': iso(now), 'last_run_utc': iso(now - datetime.timedelta(hours=3)),
         'last_status': 'ok', 'rows': 277517},
        {'source': 'neo_ca', 'last_ingested_utc': iso(now), 'last_run_utc': iso(now - datetime.timedelta(days=3)),
         'last_status': 'ok', 'rows': 34029, 'rows_recorded': 34008, 'rows_predicted': 21,
         'predicted_through_utc': '2027-01-17T19:48:00Z'},
    ])
    monkeypatch.setattr(portal_app, '_romakon', lambda: fake)
    body = client.get('/api/status').get_json()
    assert body['baselines']['sources']['kp']['stale'] is False
    assert body['baselines']['sources']['neo_ca']['stale'] is True
    assert body['baselines']['sources']['kp']['rows'] == 277517
    neo = body['baselines']['sources']['neo_ca']
    assert neo['rows'] == neo['rows_recorded'] + neo['rows_predicted']  # held = recorded + predicted
    assert body['baselines']['counting'].endswith('/romakon#counting')
    assert body['baselines_ok'] is False

    monkeypatch.setattr(portal_app, '_romakon', lambda: None)
    body = client.get('/api/status').get_json()
    assert body['baselines'] == {'available': False, 'reason': 'archive not available'}
    assert body['baselines_ok'] is False


# ---------------------------------------------------------------------------
# Historical context from the Romakon archive (stage 2 of the archive work)
# ---------------------------------------------------------------------------

@pytest.fixture
def baselines_db(monkeypatch):
    import app as portal_app
    fake = FakeRomakon(
        kp=[(f'19{32 + i}-01-01T00:00:00Z', float(i)) for i in range(10)],  # Kp 0..9, from 1932
        neo=[('1900-01-04T00:00:00Z', 0.04), ('1950-01-01T00:00:00Z', 0.03), ('2000-01-01T00:00:00Z', 0.02),
             ('2020-01-01T00:00:00Z', 0.01), ('2099-01-01T00:00:00Z', 0.001)])  # the last one is a prediction
    monkeypatch.setattr(portal_app, '_romakon', lambda: fake)
    return portal_app

def test_kp_context_says_how_often_this_level_was_reached(baselines_db):
    ctx = baselines_db._kp_context(7.0)
    assert ctx['text'] == 'Kp 7 or higher in 30% of the 10 three-hour readings since 1932.'
    assert baselines_db._kp_context(4.33)['text'].startswith('Kp 4.33 or higher in 50%')
    # A quiet reading is described by how often it was this calm, not "or higher in 90%".
    assert baselines_db._kp_context(1.0)['text'] == 'Kp 1 or lower in 20% of the 10 three-hour readings since 1932.'


def test_neo_context_ranks_passes_within_range_and_says_when_outside(baselines_db):
    inside = baselines_db._neo_context(0.015)
    assert inside['text'] == 'closer than 75% of the 4 approaches within 0.05 AU since 1900'
    outside = baselines_db._neo_context(0.057)
    assert outside == {'within_range': False, 'approaches': 4, 'since': '1900',
                       'text': 'outside the 0.05 AU close-approach range'}


def test_context_is_omitted_without_the_archive(monkeypatch, tmp_path):
    import app as portal_app
    monkeypatch.setattr(portal_app, 'ROMAKON_HOME', str(tmp_path))  # no romakon.py here
    monkeypatch.setattr(portal_app, '_romakon_module', None)
    assert portal_app._kp_context(5.0) is None and portal_app._neo_context(0.01) is None
