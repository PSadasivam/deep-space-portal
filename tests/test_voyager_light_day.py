"""Tests for the Voyager 1 historical milestone, explainer page, and story revision."""

import datetime as dt
import re
from pathlib import Path

import pytest

import app as portal_app
from app import app

MILESTONE_PAGES = ["/", "/voyager", "/voyager-story", "/voyager-light-day"]


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.mark.parametrize("path", MILESTONE_PAGES)
def test_retired_banner_absent_but_explainer_link_preserved(client, path):
    response = client.get(path)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "lightDayBanner" not in html
    assert "ldClock" not in html
    assert "Countdown to a milestone" not in html
    assert "Milestone reached" not in html
    assert 'href="/voyager-light-day"' in html


@pytest.mark.parametrize("days,one_way,round_trip", [
    (3, "almost a full day", "nearly 2 full days"),
    (-3, "more than a full day", "more than 2 full days"),
])
def test_light_time_wording_preserved(client, monkeypatch, days, one_way, round_trip):
    monkeypatch.setattr(portal_app, "ONE_LIGHT_DAY_UTC", dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days))
    facts = client.get("/voyager").get_data(as_text=True)
    story = client.get("/voyager-story").get_data(as_text=True)
    assert one_way in facts
    assert round_trip in facts
    assert one_way in story


@pytest.mark.parametrize("path", ["/voyager-light-day", "/voyager-story", "/ai-index"])
def test_milestone_is_historical(client, path):
    html = client.get(path).get_data(as_text=True)
    assert "Voyager 1 became the first human-made object" in html
    assert "Voyager 1 becomes" not in html
    assert "November 18, 2026" in html


def test_light_day_page_states_checked_findings(client):
    resp = client.get("/voyager-light-day")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    for expected in ("25,902,068,356 km", "10:16:07 UTC", "February 4, 2027", "April 24, 2027",
                     "1.4 minutes", "02:18 UTC on November 19", "/images/voyager1_light_day.png"):
        assert expected in html


@pytest.mark.parametrize("name", ["voyager1_light_day.png", "voyager1_light_day_large.png"])
def test_light_day_figure_is_served(client, name):
    resp = client.get(f"/images/{name}")
    assert resp.status_code == 200 and resp.mimetype == "image/png"


def test_light_day_page_in_sitemap(client):
    assert "https://prabhusadasivam.com/voyager-light-day</loc>" in client.get("/sitemap.xml").get_data(as_text=True)


def test_story_revision_four_and_history(client):
    html = client.get("/voyager-story").get_data(as_text=True)
    for expected in ('id="revisions"', "Revision 6 &mdash; December 21, 2026",
                     "Revision 5 &mdash; December 21, 2026", "1/30,000",
                     "Revision 4 &mdash; December 20, 2026",
                     "Revision 3 &mdash; November 1, 2026", "Revision 2 &mdash; May 11, 2026",
                     "Revision 1 &mdash; May 11, 2026", "Big Bang", "October 18 and 19", "1.7 light-years",
                     "faint ring system", 'href="/voyager-light-day"'):
        assert expected in html
    assert "Four faint rings" not in html
    assert "a 48-year mission" not in html


def test_light_time_uses_earth_distance_on_milestone_day():
    stats = portal_app._voyager1_live_stats(dt.date(2026, 11, 18))
    assert stats["light_time_one_way_hours"] == 24.0


TEMPLATES = Path(__file__).resolve().parent.parent / "templates"
