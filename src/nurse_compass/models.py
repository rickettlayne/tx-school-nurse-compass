"""Typed content model and validation for the guide's YAML files."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
STATUSES = {"verified", "review"}
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


class ContentError(ValueError):
    """Raised when a content file is missing data or is malformed."""


def _require(data: dict, key: str, where: str):
    value = data.get(key)
    if value in (None, "", []):
        raise ContentError(f"{where}: missing required field '{key}'")
    return value


def _check_id(value: str, where: str) -> str:
    if not ID_PATTERN.match(value):
        raise ContentError(f"{where}: id '{value}' must be lowercase words joined by hyphens")
    return value


def _check_url(value: str, where: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ContentError(f"{where}: citation URL must be https: {value}")
    return value


def _to_date(value, where: str) -> dt.date:
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError as exc:
        raise ContentError(f"{where}: '{value}' is not a YYYY-MM-DD date") from exc


@dataclass(frozen=True)
class Citation:
    label: str
    url: str


@dataclass(frozen=True)
class CalendarItem:
    month: int
    label: str

    @property
    def month_name(self) -> str:
        return MONTHS[self.month - 1]


@dataclass
class Requirement:
    id: str
    title: str
    summary: str
    actions: list[str]
    applies_to: str
    frequency: str
    citations: list[Citation]
    status: str
    last_verified: dt.date
    deadline: str | None = None
    recent_change: str | None = None
    calendar: list[CalendarItem] = field(default_factory=list)
    topic_id: str = ""
    short_text: str | None = None
    staff: str | None = None
    family_section: str | None = None
    when: list[str] = field(default_factory=list)

    @property
    def short(self) -> str:
        """One-line answer: the optional `short` field, else the summary's first sentence."""
        if self.short_text:
            return self.short_text
        match = re.match(r"(.+?[.!?])(\s|$)", self.summary)
        return match.group(1) if match else self.summary

    def needs_review(self, today: dt.date, review_after_days: int) -> bool:
        too_old = (today - self.last_verified).days > review_after_days
        return self.status == "review" or too_old

    @classmethod
    def from_dict(cls, data: dict, topic_id: str) -> "Requirement":
        where = f"topic '{topic_id}' requirement '{data.get('id', '?')}'"
        status = _require(data, "status", where)
        if status not in STATUSES:
            raise ContentError(f"{where}: status must be one of {sorted(STATUSES)}")
        citations = [
            Citation(_require(c, "label", where), _check_url(_require(c, "url", where), where))
            for c in _require(data, "citations", where)
        ]
        calendar = []
        for item in data.get("calendar") or []:
            month = int(_require(item, "month", where))
            if not 1 <= month <= 12:
                raise ContentError(f"{where}: calendar month must be 1-12")
            calendar.append(CalendarItem(month, _require(item, "label", where)))
        return cls(
            id=_check_id(_require(data, "id", where), where),
            title=_require(data, "title", where),
            summary=" ".join(str(_require(data, "summary", where)).split()),
            actions=list(_require(data, "actions", where)),
            applies_to=_require(data, "applies_to", where),
            frequency=_require(data, "frequency", where),
            citations=citations,
            status=status,
            last_verified=_to_date(_require(data, "last_verified", where), where),
            deadline=data.get("deadline"),
            recent_change=" ".join(str(data["recent_change"]).split()) if data.get("recent_change") else None,
            calendar=calendar,
            topic_id=topic_id,
            short_text=data.get("short"),
            staff=data.get("staff"),
            family_section=data.get("family_section"),
            when=list(data.get("when") or []),
        )


@dataclass
class Topic:
    id: str
    title: str
    category: str
    summary: str
    requirements: list[Requirement]
    order: int = 0

    @classmethod
    def from_dict(cls, data: dict, order: int = 0) -> "Topic":
        where = f"topic '{data.get('id', '?')}'"
        topic_id = _check_id(_require(data, "id", where), where)
        reqs = [Requirement.from_dict(r, topic_id) for r in _require(data, "requirements", where)]
        return cls(
            id=topic_id,
            title=_require(data, "title", where),
            category=_require(data, "category", where),
            summary=" ".join(str(_require(data, "summary", where)).split()),
            requirements=reqs,
            order=order,
        )


@dataclass(frozen=True)
class Change:
    date: dt.date
    source: str
    title: str
    summary: str
    topics: tuple[str, ...]


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    url: str
    topics: tuple[str, ...]
    watch_url: str | None = None  # where the watcher reads the text, if not at url
    must_contain: str | None = None  # text that proves the real page was served


def profile_tags(site: dict) -> set[str]:
    """All tags the workflow's campus profile questions can set."""
    tags = set()
    for q in site.get("profile") or []:
        if q.get("multi"):
            tags.update(o["tag"] for o in q["options"])
        else:
            tags.add(q["tag"])
    return tags


@dataclass
class Category:
    name: str
    when: str
    topics: list[Topic]

    @property
    def slug(self) -> str:
        return re.sub(r"[^a-z0-9]+", "-", self.name.lower()).strip("-")


@dataclass
class Guide:
    site: dict
    topics: list[Topic]
    changes: list[Change]
    sources: list[Source]
    family: list["FamilyGuide"] = field(default_factory=list)

    @property
    def requirements(self) -> list[Requirement]:
        return [r for t in self.topics for r in t.requirements]

    def topic(self, topic_id: str) -> Topic:
        for t in self.topics:
            if t.id == topic_id:
                return t
        raise KeyError(topic_id)

    def categories(self) -> list["Category"]:
        """Topics grouped into sections, in the order set in site.yaml (then any others)."""
        grouped: dict[str, list[Topic]] = {}
        for t in self.topics:
            grouped.setdefault(t.category, []).append(t)
        configured = self.site.get("categories") or []
        result = [Category(c["name"], c.get("when", ""), grouped.pop(c["name"])) for c in configured
                  if c["name"] in grouped]
        result += [Category(name, "", topics) for name, topics in grouped.items()]
        return result

    def calendar(self) -> list[tuple[str, list[tuple[CalendarItem, Requirement]]]]:
        """Calendar items grouped by month, in school-year order (July to June)."""
        by_month: dict[int, list] = {m: [] for m in range(1, 13)}
        for req in self.requirements:
            for item in req.calendar:
                by_month[item.month].append((item, req))
        school_year = list(range(7, 13)) + list(range(1, 7))
        return [(MONTHS[m - 1], by_month[m]) for m in school_year if by_month[m]]


@dataclass
class FamilySection:
    id: str
    title: str
    items: list[str]


@dataclass
class FamilyGuide:
    """The plain-language family guide in one language."""

    code: str
    name: str
    english_name: str
    dir: str
    reviewed: bool
    ui: dict
    sections: list[FamilySection]

    UI_KEYS = ("title", "intro", "languages", "print", "translation_note", "ask_nurse", "disclaimer")

    @classmethod
    def from_dict(cls, data: dict) -> "FamilyGuide":
        where = f"family guide '{data.get('code', '?')}'"
        direction = data.get("dir", "ltr")
        if direction not in ("ltr", "rtl"):
            raise ContentError(f"{where}: dir must be ltr or rtl")
        ui = _require(data, "ui", where)
        for key in cls.UI_KEYS:
            if key not in ui:
                raise ContentError(f"{where}: ui is missing '{key}'")
        sections = [
            FamilySection(
                id=_check_id(_require(s, "id", where), where),
                title=_require(s, "title", where),
                items=list(_require(s, "items", where)),
            )
            for s in _require(data, "sections", where)
        ]
        return cls(
            code=_require(data, "code", where),
            name=_require(data, "name", where),
            english_name=_require(data, "english_name", where),
            dir=direction,
            reviewed=bool(data.get("reviewed", False)),
            ui=ui,
            sections=sections,
        )
