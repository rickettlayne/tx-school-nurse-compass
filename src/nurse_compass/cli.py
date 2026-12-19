"""Command line: build, preview, validate and watch for law changes.

    nurse-compass build            # write the website to ./site
    nurse-compass serve            # build, then preview at http://127.0.0.1:8000
    nurse-compass validate         # check every content file
    nurse-compass review           # list requirements that need re-verification
    nurse-compass watch            # check official sources for changes
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import http.server
import json
import sys
from pathlib import Path

from . import watch
from .build import build_site
from .loader import DEFAULT_CONTENT_DIR, load_guide
from .models import ContentError


def _cmd_build(args) -> int:
    guide = load_guide(args.content)
    pages = build_site(guide, args.out)
    print(f"Built {len(pages)} pages into {args.out}/")
    return 0


def _cmd_serve(args) -> int:
    _cmd_build(args)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(args.out))
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        print(f"Preview at http://127.0.0.1:{args.port}/  (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


def _cmd_validate(args) -> int:
    guide = load_guide(args.content)
    print(
        f"OK: {len(guide.topics)} topics, {len(guide.requirements)} requirements, "
        f"{len(guide.sources)} watched sources, {len(guide.changes)} change-log entries."
    )
    return 0


def _cmd_review(args) -> int:
    guide = load_guide(args.content)
    today = dt.date.today()
    days = int(guide.site.get("review_after_days", 365))
    due = [r for r in guide.requirements if r.needs_review(today, days)]
    for r in due:
        reason = "marked for review" if r.status == "review" else f"last verified {r.last_verified}"
        print(f"- [{r.topic_id}] {r.title} ({reason})")
    print(f"\n{len(due)} of {len(guide.requirements)} requirements need re-verification.")
    return 0


def _cmd_watch(args) -> int:
    guide = load_guide(args.content)
    lock_path = Path(args.content) / "sources.lock.json"
    lock = watch.load_lock(lock_path)
    today = dt.date.today()
    results = watch.check_sources(guide.sources, lock)
    report = watch.report_markdown(results, today)
    print(report)
    if args.report:
        Path(args.report).write_text(report, encoding="utf-8")
    if args.update:
        lock_path.write_text(json.dumps(watch.updated_lock(lock, results, today), indent=2) + "\n", encoding="utf-8")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nurse-compass", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--content", type=Path, default=DEFAULT_CONTENT_DIR, help="content folder")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("build", help="build the static website")
    p.add_argument("--out", type=Path, default=Path("site"))
    p.set_defaults(func=_cmd_build)

    p = sub.add_parser("serve", help="build and preview locally")
    p.add_argument("--out", type=Path, default=Path("site"))
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(func=_cmd_serve)

    sub.add_parser("validate", help="validate content files").set_defaults(func=_cmd_validate)
    sub.add_parser("review", help="list requirements due for re-verification").set_defaults(func=_cmd_review)

    p = sub.add_parser("watch", help="check official sources for changes")
    p.add_argument("--update", action="store_true", help="save new fingerprints to sources.lock.json")
    p.add_argument("--report", help="also write the markdown report to this file")
    p.set_defaults(func=_cmd_watch)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ContentError as exc:
        print(f"Content error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
