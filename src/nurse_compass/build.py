"""Render the guide into a static website (no server or database needed)."""

from __future__ import annotations

import datetime as dt
import json
import re
import shutil
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from .models import Guide

PACKAGE_DIR = Path(__file__).resolve().parent


def make_env() -> Environment:
    env = Environment(
        loader=PackageLoader("nurse_compass", "templates"),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["longdate"] = lambda d: f"{d:%B} {d.day}, {d.year}"
    return env


def with_synonyms(text: str, groups: list[list[str]]) -> str:
    """Add the other words of every synonym group that the text mentions."""
    extra = [
        " ".join(group)
        for group in groups
        if any(re.search(rf"\b{re.escape(word)}", text, re.IGNORECASE) for word in group)
    ]
    return " ".join([text, *extra])


def search_index(guide: Guide) -> list[dict]:
    groups = guide.site.get("search_synonyms") or []
    return [
        {
            "id": r.id,
            "title": r.title,
            "topic": guide.topic(r.topic_id).title,
            "url": f"topics/{r.topic_id}.html#{r.id}",
            # Searched in this order of importance (see app.js).
            "heading": with_synonyms(r.title, groups),
            "short": with_synonyms(r.short, groups),
            "text": with_synonyms(
                " ".join([r.summary, r.applies_to, r.staff or "", *r.actions, *(c.label for c in r.citations)]), groups
            ),
        }
        for r in guide.requirements
    ]


def workflow_data(guide: Guide, needs_review: set[str]) -> dict:
    """Everything the guided workflow page needs, as plain JSON."""
    return {
        "profile": guide.site.get("profile") or [],
        "stages": [
            {
                "id": cat.slug,
                "name": cat.name,
                "when": cat.when,
                "rules": [
                    {
                        "id": r.id,
                        "title": r.title,
                        "short": r.short,
                        "actions": r.actions,
                        "staff": r.staff,
                        "family": r.family_section,
                        "when": r.when,
                        "deadline": r.deadline or r.frequency,
                        "review": r.id in needs_review,
                        "url": f"topics/{r.topic_id}.html#{r.id}",
                        "law": [{"label": c.label, "url": c.url} for c in r.citations],
                    }
                    for t in cat.topics for r in t.requirements
                ],
            }
            for cat in guide.categories()
        ],
        "family": [
            {
                "code": f.code, "name": f.name, "dir": f.dir, "reviewed": f.reviewed,
                "note": f.ui.get("translation_note", ""), "title": f.ui["title"],
                "ask": f.ui["ask_nurse"],
                "sections": {sec.id: {"title": sec.title, "items": sec.items} for sec in f.sections},
            }
            for f in guide.family
        ],
    }


def _json_for_html(data) -> str:
    # Safe inside a <script> element.
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def build_site(guide: Guide, out_dir: Path, today: dt.date | None = None) -> list[Path]:
    """Write the full site to out_dir and return the list of pages written."""
    today = today or dt.date.today()
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / "topics").mkdir(parents=True)
    (out_dir / "family").mkdir()
    shutil.copytree(PACKAGE_DIR / "static", out_dir / "assets")

    env = make_env()
    review_days = int(guide.site.get("review_after_days", 365))
    needs_review = {r.id for r in guide.requirements if r.needs_review(today, review_days)}
    common = {
        "site": guide.site,
        "guide": guide,
        "needs_review": needs_review,
        "today": today,
        "build_year": today.year,
    }

    pages: list[tuple[str, str, dict]] = [
        ("index.html", "index.html", {"root": "", "page": "home"}),
        ("quick-reference.html", "quick_reference.html", {"root": "", "page": "quick"}),
        ("calendar.html", "calendar.html", {"root": "", "page": "calendar"}),
        ("checklist.html", "checklist.html", {"root": "", "page": "checklist"}),
        ("changes.html", "changes.html", {"root": "", "page": "changes"}),
        ("about.html", "about.html", {"root": "", "page": "about"}),
        ("planner.html", "planner.html", {"root": "", "page": "planner"}),
        ("workflow.html", "workflow.html", {"root": "", "page": "workflow",
                                            "wf_json": _json_for_html(workflow_data(guide, needs_review))}),
    ]
    if guide.family:
        pages.append(("family/index.html", "family_index.html", {"root": "../", "page": "family"}))
        for fam in guide.family:
            pages.append(
                (f"family/{fam.code}.html", "family.html", {"root": "../", "page": "family", "fam": fam})
            )
    for topic in guide.topics:
        pages.append(
            (f"topics/{topic.id}.html", "topic.html", {"root": "../", "page": "topic", "topic": topic})
        )

    written = []
    for rel_path, template, ctx in pages:
        html = env.get_template(template).render(**common, **ctx)
        path = out_dir / rel_path
        path.write_text(html, encoding="utf-8")
        written.append(path)

    # A .js file (not .json) so search also works when pages are opened from disk.
    index_js = "window.SEARCH_INDEX = " + json.dumps(search_index(guide)) + ";\n"
    (out_dir / "assets" / "search-index.js").write_text(index_js, encoding="utf-8")
    (out_dir / ".nojekyll").write_text("", encoding="utf-8")
    return written
