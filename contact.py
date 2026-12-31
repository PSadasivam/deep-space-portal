"""Contact Prabhu: store each message first, then email it to the author through Amazon SES.

Storage is a small SQLite file in the Flask instance folder (git-ignored). Email delivery is
best effort: if SES is not configured or fails, the message is still kept and marked unsent.
Configuration (server environment): CONTACT_TO (required for email), CONTACT_FROM (defaults to
CONTACT_TO; must be an SES-verified identity) and AWS_REGION (defaults to us-east-2).
"""

import hashlib
import hmac
import logging
import os
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

log = logging.getLogger(__name__)

MIN_SECONDS = 3            # faster than any person can read and write a message
MAX_AGE_SECONDS = 2 * 3600
RETENTION_DAYS = 365
LIMITS = {'first_name': 100, 'last_name': 100, 'email': 254, 'message': 5000}
MIN_MESSAGE = 10
_EMAIL = re.compile(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$")
_SAFE_PATH = re.compile(r"^/[A-Za-z0-9/_\-.]{0,200}$")


def _key(instance_path):
    """Per-server signing key shared by all workers; created once, never committed."""
    path = Path(instance_path) / 'contact_key'
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as handle:
            handle.write(os.urandom(32))
    except FileExistsError:
        pass
    for _ in range(20):  # another worker may still be writing it
        key = path.read_bytes()
        if len(key) == 32:
            return key
        time.sleep(0.05)
    raise RuntimeError('contact signing key is unreadable')


def issue_token(instance_path, now=None):
    stamp = str(int(now if now is not None else time.time()))
    mac = hmac.new(_key(instance_path), stamp.encode(), hashlib.sha256).hexdigest()
    return f'{stamp}.{mac}'


def check_token(instance_path, token, now=None):
    """'ok', 'fast' (submitted too quickly to be a person), 'expired' or 'invalid'."""
    try:
        stamp, mac = (token or '').split('.', 1)
        issued = int(stamp)
    except ValueError:
        return 'invalid'
    expected = hmac.new(_key(instance_path), stamp.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, expected):
        return 'invalid'
    age = (now if now is not None else time.time()) - issued
    if age < MIN_SECONDS:
        return 'fast'
    if age > MAX_AGE_SECONDS:
        return 'expired'
    return 'ok'


def validate(form):
    """Return (clean values, {field: message}) for the four required fields."""
    values = {field: (form.get(field) or '').strip() for field in LIMITS}
    for field in ('first_name', 'last_name', 'email'):
        values[field] = ' '.join(values[field].split())  # no line breaks in header-like fields
    labels = {'first_name': 'first name', 'last_name': 'last name', 'email': 'email', 'message': 'message'}
    errors = {}
    for field, limit in LIMITS.items():
        if not values[field]:
            errors[field] = f'Please enter your {labels[field]}.'
        elif len(values[field]) > limit:
            errors[field] = f'Please keep your {labels[field]} under {limit:,} characters.'
    if 'email' not in errors and not _EMAIL.match(values['email']):
        errors['email'] = 'Please enter a valid email address.'
    if 'message' not in errors and len(values['message']) < MIN_MESSAGE:
        errors['message'] = f'Please write at least {MIN_MESSAGE} characters.'
    return values, errors


def safe_origin(path):
    return path if path and _SAFE_PATH.match(path) else None


def _connect(db_path):
    db = sqlite3.connect(db_path, timeout=10)
    db.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY, received_utc TEXT NOT NULL, first_name TEXT NOT NULL,
        last_name TEXT NOT NULL, email TEXT NOT NULL, message TEXT NOT NULL,
        from_page TEXT, emailed INTEGER NOT NULL DEFAULT 0)""")
    return db


def store(db_path, values, from_page=None, now=None):
    """Save the message and purge anything older than the retention period; returns the row id."""
    received = now or datetime.now(timezone.utc)
    cutoff = (received - timedelta(days=RETENTION_DAYS)).isoformat(timespec='seconds')
    with _connect(db_path) as db:
        db.execute('DELETE FROM messages WHERE received_utc < ?', (cutoff,))
        cursor = db.execute(
            'INSERT INTO messages (received_utc, first_name, last_name, email, message, from_page) '
            'VALUES (?, ?, ?, ?, ?, ?)',
            (received.isoformat(timespec='seconds'), values['first_name'], values['last_name'],
             values['email'], values['message'], safe_origin(from_page)))
        return cursor.lastrowid


def mark_emailed(db_path, row_id):
    with _connect(db_path) as db:
        db.execute('UPDATE messages SET emailed = 1 WHERE id = ?', (row_id,))


def send_email(values, from_page=None, row_id=None):
    """Email the message to the author through SES. Returns True on success; never raises."""
    to = os.environ.get('CONTACT_TO')
    if not to:
        log.warning('CONTACT_TO is not set; contact message %s stored but not emailed', row_id)
        return False
    sender = os.environ.get('CONTACT_FROM', to)
    name = f"{values['first_name']} {values['last_name']}"
    body = (f"{values['message']}\n\n"
            f"From: {name} <{values['email']}>\n"
            f"Sent from: https://prabhusadasivam.com{safe_origin(from_page) or '/contact'}\n"
            f"Message #{row_id}. Reply to this email to answer {values['first_name']} directly.\n")
    try:
        import boto3
        client = boto3.client('sesv2', region_name=os.environ.get('AWS_REGION', 'us-east-2'))
        client.send_email(
            FromEmailAddress=f"Prabhu's Deep Space Labs <{sender}>",
            Destination={'ToAddresses': [to]},
            ReplyToAddresses=[values['email']],
            Content={'Simple': {
                'Subject': {'Data': f'Deep Space Labs: message from {name}'[:200], 'Charset': 'UTF-8'},
                'Body': {'Text': {'Data': body, 'Charset': 'UTF-8'}}}})
        return True
    except Exception:  # delivery is best effort; the message is already stored
        log.exception('SES delivery failed for contact message %s', row_id)
        return False
