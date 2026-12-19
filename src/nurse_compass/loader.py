"""Load and cross-check all content files."""

from __future__ import annotations

from pathlib import Path

import yaml

from .models import Change, ContentError, Guide, Source, Topic, _check_url, _to_date

DEFAULT_CONTENT_DIR = Path(__file__).resolve().parents[2] / "content"


def _read_yaml(path: Path):
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_guide(content_dir: Path = DEFAULT_CONTENT_DIR) -> Guide:
    content_dir = Path(content_dir)
    site = _read_yaml(content_dir / "site.yaml")
    site["content_reviewed"] = _to_date(site["content_reviewed"], "site.yaml")

    topic_files = sorted((content_dir / "topics").glob("*.yaml"))
    if not topic_files:
        raise ContentError(f"No topic files found in {content_dir / 'topics'}")
    topics = [Topic.from_dict(_read_yaml(p), order=i) for i, p in enumerate(topic_files)]

    changes = [
        Change(
            date=_to_date(c["date"], "changes.yaml"),
            source=c["source"],
            title=c["title"],
            summary=c["summary"],
            topics=tuple(c.get("topics", [])),
        )
        for c in _read_yaml(content_dir / "changes.yaml") or []
    ]
    changes.sort(key=lambda c: c.date, reverse=True)

    sources = [
        Source(s["id"], s["title"], _check_url(s["url"], "sources.yaml"), tuple(s.get("topics", [])))
        for s in _read_yaml(content_dir / "sources.yaml") or []
    ]

    guide = Guide(site=site, topics=topics, changes=changes, sources=sources)
    _cross_check(guide)
    return guide


def _cross_check(guide: Guide) -> None:
    topic_ids = [t.id for t in guide.topics]
    _no_duplicates(topic_ids, "topic id")
    _no_duplicates([r.id for r in guide.requirements], "requirement id")
    _no_duplicates([s.id for s in guide.sources], "source id")
    known = set(topic_ids)
    for change in guide.changes:
        for t in change.topics:
            if t not in known:
                raise ContentError(f"changes.yaml: '{change.title}' refers to unknown topic '{t}'")
    for source in guide.sources:
        for t in source.topics:
            if t not in known:
                raise ContentError(f"sources.yaml: '{source.id}' refers to unknown topic '{t}'")


def _no_duplicates(values: list[str], what: str) -> None:
    seen = set()
    for v in values:
        if v in seen:
            raise ContentError(f"Duplicate {what}: '{v}'")
        seen.add(v)
