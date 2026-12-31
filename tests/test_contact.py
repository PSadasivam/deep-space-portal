"""Tests for Contact Prabhu (/contact): storage first, email best effort, spam safeguards."""

import re
import sqlite3
import time

import pytest

import app as portal_app
import contact
from app import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    app.config["TESTING"] = True
    portal_app.limiter.enabled = False
    monkeypatch.setattr(app, "instance_path", str(tmp_path))
    sent = []
    monkeypatch.setattr(contact, "send_email", lambda values, page, row: sent.append((values, page, row)) or True)
    with app.test_client() as client:
        client.sent = sent
        client.db = tmp_path / "contact.db"
        yield client
    portal_app.limiter.enabled = True


def _form(client, **overrides):
    html = client.get("/contact?from=/andromeda/leadership").get_data(as_text=True)
    token = re.search(r'name="token" value="([^"]+)"', html)[1]
    stamp = token.split(".")[0]
    # Pretend the page was opened a minute ago so the minimum-time check passes.
    token = contact.issue_token(app.instance_path, now=int(stamp) - 60)
    form = {"token": token, "from_page": "/andromeda/leadership", "website": "",
            "first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.org",
            "message": "A question about the three-clock timeline."}
    form.update(overrides)
    return form


def _rows(client):
    if not client.db.exists():
        return []
    with sqlite3.connect(client.db) as db:
        return db.execute("SELECT first_name, email, message, from_page, emailed FROM messages").fetchall()


def test_form_has_only_the_four_requested_fields(client):
    html = client.get("/contact").get_data(as_text=True)
    assert "<h1>Get in touch</h1>" in html and "Contact Prabhu" in html
    for name in ("first_name", "last_name", "email", "message"):
        assert f'name="{name}"' in html
    for absent in ("phone", "Reason for Contact", "Billing"):
        assert absent.lower() not in html.lower()
    assert "never shared" in html and "deleted after" not in html


def test_valid_message_is_stored_then_emailed(client):
    response = client.post("/contact", data=_form(client))
    assert response.status_code == 303 and response.headers["Location"].endswith("/contact?sent=1")
    assert _rows(client) == [("Ada", "ada@example.org", "A question about the three-clock timeline.",
                              "/andromeda/leadership", 1)]
    assert client.sent[0][0]["last_name"] == "Lovelace"
    assert "Thank you" in client.get("/contact?sent=1").get_data(as_text=True)


def test_message_is_kept_when_email_fails(client, monkeypatch):
    monkeypatch.setattr(contact, "send_email", lambda *args: False)
    client.post("/contact", data=_form(client))
    assert _rows(client)[0][4] == 0


@pytest.mark.parametrize("overrides", [{"website": "http://spam.example"}, {"token": "nonsense"}])
def test_bots_are_thanked_but_nothing_is_stored(client, overrides):
    response = client.post("/contact", data=_form(client, **overrides))
    assert response.status_code == 303
    assert _rows(client) == [] and client.sent == []


def test_instant_submission_is_treated_as_a_bot(client):
    form = _form(client, token=contact.issue_token(app.instance_path))
    client.post("/contact", data=form)
    assert _rows(client) == []


def test_invalid_input_is_returned_with_messages_and_kept_values(client):
    response = client.post("/contact", data=_form(client, email="not-an-email", message="hi"))
    html = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "Please enter a valid email address." in html and "at least 10 characters" in html
    assert 'value="Ada"' in html and _rows(client) == []


def test_cross_site_post_is_rejected(client):
    response = client.post("/contact", data=_form(client), headers={"Origin": "https://evil.example"})
    assert response.status_code == 403 and _rows(client) == []


def test_header_like_fields_cannot_carry_line_breaks():
    values, errors = contact.validate({"first_name": "Ada\r\nBcc: x@y.z", "last_name": "L",
                                       "email": "a@b.co", "message": "Long enough message."})
    assert errors == {} and "\n" not in values["first_name"]


def test_messages_are_kept_indefinitely(tmp_path):
    from datetime import datetime, timedelta, timezone
    db = tmp_path / "c.db"
    values = {"first_name": "A", "last_name": "B", "email": "a@b.co", "message": "x" * 20}
    now = datetime.now(timezone.utc)
    contact.store(db, values, now=now - timedelta(days=3 * 365))
    contact.store(db, values, now=now)
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 2


def test_posts_are_rate_limited(client):
    portal_app.limiter.enabled = True
    portal_app.limiter.reset()
    codes = [client.post("/contact", data=_form(client)).status_code for _ in range(6)]
    portal_app.limiter.reset()
    assert codes[:5] == [303] * 5 and codes[5] == 429


def test_footer_links_to_contact_with_origin(client):
    html = client.get("/andromeda/leadership").get_data(as_text=True)
    footer = re.search(r'<footer id="site-footer">.*?</footer>', html, re.S)[0]
    assert 'href="/contact?from=/andromeda/leadership">Contact Prabhu</a>' in footer


def test_token_expires(tmp_path):
    token = contact.issue_token(tmp_path, now=time.time() - 3 * 3600)
    assert contact.check_token(tmp_path, token) == "expired"


def test_head_request_with_a_form_body_never_submits(client):
    form = _form(client)
    client.open("/contact", method="HEAD", data=form)
    assert _rows(client) == [] and client.sent == []


def test_each_form_can_send_only_once(client):
    form = _form(client)
    for _ in range(3):
        assert client.post("/contact", data=form).status_code == 303
    assert len(_rows(client)) == 1 and len(client.sent) == 1


def test_site_wide_hourly_cap_is_shared_through_the_database(client, monkeypatch):
    monkeypatch.setattr(contact, "HOURLY_CAP", 2)
    for _ in range(2):
        client.post("/contact", data=_form(client))
    response = client.post("/contact", data=_form(client))
    assert response.status_code == 429 and "try again in an hour" in response.get_data(as_text=True)
    assert len(_rows(client)) == 2


def test_tokens_from_forms_opened_before_nonces_still_verify(tmp_path):
    import hashlib, hmac
    stamp = str(int(time.time()) - 60)
    mac = hmac.new(contact._key(tmp_path), stamp.encode(), hashlib.sha256).hexdigest()
    assert contact.check_token(tmp_path, f"{stamp}.{mac}") == "ok"


def test_contact_page_sends_a_strict_policy_allowing_only_its_own_scripts(client):
    import base64, hashlib
    response = client.get("/contact")
    policy = response.headers["Content-Security-Policy"]
    script = re.search(r"<script>(.*?)</script>", response.get_data(as_text=True), re.S)[1]
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    assert f"'sha256-{digest}'" in policy and "'unsafe-inline'" not in policy.split("style-src")[0]
    assert "frame-ancestors 'none'" in policy and "form-action 'self'" in policy
