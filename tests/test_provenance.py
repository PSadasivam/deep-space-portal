"""Every Voyager data API must say what its numbers are: measured, model or simulated."""

import pytest

import app as portal_app
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["RATELIMIT_ENABLED"] = False
    with app.test_client() as client:
        yield client


@pytest.mark.parametrize("path", ["/api/plasma?hours=6", "/api/density?hours=6"])
def test_pws_apis_declare_simulated_data(client, path):
    data = client.get(path).get_json()
    assert data["data_kind"] == "simulated"
    assert "not a NASA measurement" in data["data_source"]


def test_simulated_density_matches_published_voyager1_range(client):
    data = client.get("/api/density?hours=12").get_json()
    # Gurnett et al. 2013: ~0.08 cm^-3; Ocker et al. 2021: mean ~0.12 cm^-3.
    assert 0.07 <= float(data["statistics"]["median"]) <= 0.13


def test_position_api_uses_shared_position_model(client):
    data = client.get("/api/position").get_json()
    assert data["data_kind"] == "model"
    assert float(data["distance"]) == pytest.approx(portal_app.voyager1_distance_au(), abs=0.1)


def test_hub_hero_image_is_labelled_simulated(client):
    html = client.get("/voyager").get_data(as_text=True)
    credit = html.split('class="vh-credit">', 1)[1].split("</p>", 1)[0]
    assert "hero_voyager_plasma.jpg" in html
    assert "Simulated" in credit and "not a NASA measurement" in credit


def test_concurrent_chart_rendering_does_not_fail():
    """/voyager/plasma requests two charts at once; matplotlib must not be raced."""
    import threading
    errors = []

    def render(fn):
        for _ in range(2):
            result = fn(6)
            if "error" in result:
                errors.append(result["error"])

    threads = [threading.Thread(target=render, args=(fn,)) for fn in
               (portal_app.create_plasma_plots, portal_app.create_density_plots, portal_app.create_plasma_plots)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
