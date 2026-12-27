"""Load and cross-check all content files."""

from __future__ import annotations

from pathlib import Path

import yaml

from .models import profile_tags, Change, ContentError, FamilyGuide, Guide, Source, Topic, _check_url, _to_date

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
        Source(
            s["id"],
            s["title"],
            _check_url(s["url"], "sources.yaml"),
            tuple(s.get("topics", [])),
            watch_url=_check_url(s["watch_url"], "sources.yaml") if s.get("watch_url") else None,
            must_contain=s.get("must_contain"),
        )
        for s in _read_yaml(content_dir / "sources.yaml") or []
    ]

    family = load_family(content_dir / "family")

    guide = Guide(site=site, topics=topics, changes=changes, sources=sources, family=family)
    _cross_check(guide)
    return guide


def load_family(family_dir: Path) -> list[FamilyGuide]:
    """Load the family guide in every language; English first, then by English name."""
    if not family_dir.exists():
        return []
    guides = [FamilyGuide.from_dict(_read_yaml(p)) for p in sorted(family_dir.glob("*.yaml"))]
    by_code = {g.code: g for g in guides}
    _no_duplicates([g.code for g in guides], "family guide language code")
    if "en" not in by_code:
        raise ContentError("family guide: en.yaml (the English source) is required")
    source_ids = [s.id for s in by_code["en"].sections]
    for g in guides:
        ids = [s.id for s in g.sections]
        if ids != source_ids:
            missing = sorted(set(source_ids) - set(ids))
            extra = sorted(set(ids) - set(source_ids))
            raise ContentError(
                f"family guide '{g.code}': sections must match English in the same order "
                f"(missing {missing}, extra {extra})"
            )
    others = sorted((g for g in guides if g.code != "en"), key=lambda g: g.english_name)
    return [by_code["en"], *others]


def _cross_check(guide: Guide) -> None:
    topic_ids = [t.id for t in guide.topics]
    _no_duplicates(topic_ids, "topic id")
    _no_duplicates([r.id for r in guide.requirements], "requirement id")
    _no_duplicates([s.id for s in guide.sources], "source id")
    known = set(topic_ids)
    tags = profile_tags(guide.site)
    family_ids = {sec.id for sec in guide.family[0].sections} if guide.family else set()
    for r in guide.requirements:
        for tag in r.when:
            if tag not in tags:
                raise ContentError(f"requirement '{r.id}': 'when' tag '{tag}' is not a profile question in site.yaml")
        if r.family_section and r.family_section not in family_ids:
            raise ContentError(f"requirement '{r.id}': family_section '{r.family_section}' is not in the family guide")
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
