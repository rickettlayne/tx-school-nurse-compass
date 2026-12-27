"""Law watcher: detect when an official source page changes.

Each source's readable text is fingerprinted (SHA-256) and compared with the
fingerprint saved in content/sources.lock.json. A change does not mean the
law changed (agencies edit pages for many reasons); it means a person should
re-read the source and re-verify the topics listed for it.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable

from .models import Source

USER_AGENT = "TexasSchoolNurseCompass-LawWatcher/1.0 (+https://github.com/)"
MAX_BYTES = 15 * 1024 * 1024
ATTEMPTS = 3

Fetcher = Callable[[str], tuple[bytes, str]]


class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "header", "footer"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip_depth:
            self._skip_depth -= 1

    def handle_data(self, data):
        if not self._skip_depth:
            self.parts.append(data)


def readable_text(body: bytes, content_type: str) -> str:
    """Return normalized text for HTML; PDFs and other files are fingerprinted as raw bytes."""
    if "html" not in content_type.lower():
        return hashlib.sha256(body).hexdigest()
    parser = _TextExtractor()
    parser.feed(body.decode("utf-8", errors="replace"))
    text = " ".join(parser.parts)
    return re.sub(r"\s+", " ", text).strip()


def fingerprint(body: bytes, content_type: str) -> str:
    return hashlib.sha256(readable_text(body, content_type).encode("utf-8")).hexdigest()


def http_fetch(url: str) -> tuple[bytes, str]:
    """Fetch a page, retrying so that a brief outage is not reported as a problem."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return _fetch_once(url)
        except OSError:
            if attempt == ATTEMPTS:
                raise
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")


def _fetch_once(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - https URLs validated on load
        body = resp.read(MAX_BYTES + 1)
        if len(body) > MAX_BYTES:
            raise ValueError("document is larger than the size limit")
        return body, resp.headers.get("Content-Type", "")


@dataclass
class CheckResult:
    source: Source
    status: str  # "unchanged" | "changed" | "new" | "error"
    fingerprint: str | None = None
    error: str | None = None


def load_lock(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {}


def check_sources(sources: list[Source], lock: dict, fetcher: Fetcher = http_fetch) -> list[CheckResult]:
    """Check a few pages at a time, so one slow site does not hold up the rest."""
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda source: _check_source(source, lock, fetcher), sources))


def _check_source(source: Source, lock: dict, fetcher: Fetcher) -> CheckResult:
    try:
        body, ctype = fetcher(source.watch_url or source.url)
        if source.must_contain and source.must_contain not in readable_text(body, ctype):
            raise ValueError(f"the page loaded but does not contain '{source.must_contain}'; its address may have moved")
        fp = fingerprint(body, ctype)
    except Exception as exc:  # network errors should not stop the other checks
        return CheckResult(source, "error", error=str(exc))
    previous = lock.get(source.id, {}).get("fingerprint")
    status = "new" if previous is None else ("unchanged" if previous == fp else "changed")
    return CheckResult(source, status, fingerprint=fp)


def updated_lock(lock: dict, results: list[CheckResult], today: dt.date) -> dict:
    new_lock = dict(lock)
    for r in results:
        if r.status in ("changed", "new"):
            new_lock[r.source.id] = {
                "url": r.source.watch_url or r.source.url,
                "fingerprint": r.fingerprint,
                "changed_on": today.isoformat(),
            }
    return dict(sorted(new_lock.items()))


def report_markdown(results: list[CheckResult], today: dt.date) -> str:
    changed = [r for r in results if r.status == "changed"]
    new = [r for r in results if r.status == "new"]
    errors = [r for r in results if r.status == "error"]
    lines = [f"# Law watch report, {today.isoformat()}", ""]
    if changed:
        lines += [
            "These official sources changed since the last check. Re-read each one and",
            "re-verify the listed topics, then update `last_verified` (and the text, if needed).",
            "",
        ]
        for r in changed:
            lines.append(f"- [ ] **{r.source.title}**: {r.source.url}  ")
            lines.append(f"      Topics to re-verify: {', '.join(r.source.topics)}")
    else:
        lines.append("No monitored source changed.")
    if new:
        lines += ["", "Newly tracked sources (fingerprint recorded):"]
        lines += [f"- {r.source.title}" for r in new]
    if errors:
        lines += ["", "Could not check (will retry next run):"]
        lines += [f"- {r.source.title}: {r.error}" for r in errors]
    return "\n".join(lines) + "\n"
