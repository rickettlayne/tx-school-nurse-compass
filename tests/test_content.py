import datetime as dt
import textwrap
from pathlib import Path

import pytest

from nurse_compass.loader import DEFAULT_CONTENT_DIR, load_guide
from nurse_compass.models import ContentError


@pytest.fixture(scope="module")
def guide():
    return load_guide(DEFAULT_CONTENT_DIR)


def test_real_content_loads(guide):
    assert len(guide.topics) >= 10
    assert len(guide.requirements) >= 40


def test_every_requirement_is_cited_and_actionable(guide):
    for r in guide.requirements:
        assert r.citations, r.id
        assert r.actions, r.id
        assert all(c.url.startswith("https://") for c in r.citations), r.id


def test_verification_dates_are_not_in_the_future(guide):
    tomorrow = dt.date.today() + dt.timedelta(days=1)
    for r in guide.requirements:
        assert r.last_verified < tomorrow, r.id


def test_calendar_is_in_school_year_order(guide):
    months = [m for m, _ in guide.calendar()]
    assert months[0] in ("July", "August")
    assert "June" in months


def test_review_flag(guide):
    req = guide.requirements[0]
    far_future = req.last_verified + dt.timedelta(days=10_000)
    assert req.needs_review(far_future, 365)


def _write(tmp: Path, topic_yaml: str, changes: str = "[]", sources: str = "[]") -> Path:
    (tmp / "topics").mkdir()
    (tmp / "site.yaml").write_text("name: Test\ncontent_reviewed: 2026-01-01\n")
    (tmp / "topics" / "a.yaml").write_text(textwrap.dedent(topic_yaml))
    (tmp / "changes.yaml").write_text(changes)
    (tmp / "sources.yaml").write_text(sources)
    return tmp


GOOD_TOPIC = """
id: sample
title: Sample
category: Cat
summary: Sum
requirements:
  - id: req-one
    title: One
    summary: S
    actions: [Do it]
    applies_to: All
    frequency: Annual
    status: verified
    last_verified: 2026-01-01
    citations:
      - {label: Law, url: "https://example.org/law"}
"""


def test_minimal_valid_content(tmp_path):
    g = load_guide(_write(tmp_path, GOOD_TOPIC))
    assert g.requirements[0].id == "req-one"


def test_rejects_http_citation(tmp_path):
    with pytest.raises(ContentError, match="https"):
        load_guide(_write(tmp_path, GOOD_TOPIC.replace("https://", "http://")))


def test_rejects_unknown_status(tmp_path):
    with pytest.raises(ContentError, match="status"):
        load_guide(_write(tmp_path, GOOD_TOPIC.replace("status: verified", "status: maybe")))


def test_rejects_missing_citations(tmp_path):
    bad = GOOD_TOPIC.split("    citations:")[0]
    with pytest.raises(ContentError, match="citations"):
        load_guide(_write(tmp_path, bad))


def test_rejects_change_for_unknown_topic(tmp_path):
    changes = "- {date: 2026-01-01, source: X, title: T, summary: S, topics: [nope]}\n"
    with pytest.raises(ContentError, match="unknown topic"):
        load_guide(_write(tmp_path, GOOD_TOPIC, changes=changes))
