import json
import logging

from app.core.logging import JsonFormatter, scrub
from app.services.audit.service import strip_pii
from app.services.organizations.service import make_slug


def test_scrub_removes_emails_tokens_and_phones() -> None:
    raw = (
        "user jane.doe@example.com sent Bearer abc.def.ghi with phone +91 98765 43210 "
        "and key sb_secret_abcdef123"
    )
    clean = scrub(raw)
    assert "jane.doe@example.com" not in clean
    assert "abc.def.ghi" not in clean
    assert "98765 43210" not in clean
    assert "sb_secret_abcdef123" not in clean


def test_scrub_keeps_dates_and_ids() -> None:
    text = "created 2026-11-29 for job 42 at 10:30"
    assert scrub(text) == text


def test_formatter_redacts_sensitive_extra_fields() -> None:
    record = logging.makeLogRecord(
        {"msg": "invite for %s", "args": ("x@y.com",), "levelname": "INFO", "name": "t"}
    )
    record.email = "x@y.com"
    record.status = 201
    out = json.loads(JsonFormatter().format(record))
    assert "x@y.com" not in json.dumps(out)
    assert out["email"] == "[REDACTED]"
    assert out["status"] == 201


def test_audit_metadata_drops_pii_keys() -> None:
    clean = strip_pii({"role": "admin", "email": "a@b.com", "full_name": "Jane", "count": 2})
    assert clean == {"role": "admin", "count": 2}


def test_slug_is_url_safe_and_unique() -> None:
    a, b = make_slug("Acme Recruiting!! Ltd"), make_slug("Acme Recruiting!! Ltd")
    assert a.startswith("acme-recruiting-ltd-")
    assert a != b
