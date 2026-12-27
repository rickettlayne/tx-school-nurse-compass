import datetime as dt

from nurse_compass import watch
from nurse_compass.loader import load_guide
from nurse_compass.models import Source

SRC = Source("ed-38", "Education Code ch. 38", "https://example.org/ed38", ("medication",))
PAGE = b"<html><head><script>var t=Date.now()</script></head><body><p>Sec. 38.031 Lice</p></body></html>"


def fake_fetcher(body, ctype="text/html"):
    return lambda url: (body, ctype)


def test_script_and_whitespace_changes_do_not_count():
    a = watch.fingerprint(PAGE, "text/html")
    b = watch.fingerprint(PAGE.replace(b"Date.now()", b"123").replace(b"<p>", b"<p>\n   "), "text/html")
    assert a == b


def test_text_change_is_detected():
    lock = {"ed-38": {"fingerprint": watch.fingerprint(PAGE, "text/html")}}
    changed = PAGE.replace(b"Lice", b"Lice and nits")
    [result] = watch.check_sources([SRC], lock, fake_fetcher(changed))
    assert result.status == "changed"


def test_unchanged_new_and_error():
    lock = {"ed-38": {"fingerprint": watch.fingerprint(PAGE, "text/html")}}
    assert watch.check_sources([SRC], lock, fake_fetcher(PAGE))[0].status == "unchanged"
    assert watch.check_sources([SRC], {}, fake_fetcher(PAGE))[0].status == "new"

    def boom(url):
        raise OSError("timeout")

    assert watch.check_sources([SRC], lock, boom)[0].status == "error"


def test_watch_url_is_read_and_wrong_page_is_an_error():
    seen = []
    src = Source("ed-38", "Ch. 38", "https://example.org/app", ("medication",),
                 watch_url="https://example.org/text", must_contain="Sec. 38.0")

    def fetch(url):
        seen.append(url)
        return PAGE, "text/html"

    assert watch.check_sources([src], {}, fetch)[0].status == "new"
    assert seen == ["https://example.org/text"]
    [shell] = watch.check_sources([src], {}, fake_fetcher(b"<html><body>Texas Statutes</body></html>"))
    assert shell.status == "error" and "Sec. 38.0" in shell.error


def test_every_statute_source_checks_for_its_own_text():
    for s in load_guide().sources:
        if "statutes.capitol.texas.gov" in s.url:
            assert s.watch_url and s.must_contain, s.id


def test_report_and_lock_update():
    today = dt.date(2026, 12, 19)
    results = watch.check_sources([SRC], {"ed-38": {"fingerprint": "old"}}, fake_fetcher(PAGE))
    report = watch.report_markdown(results, today)
    assert "Education Code ch. 38" in report and "medication" in report
    lock = watch.updated_lock({}, results, today)
    assert lock["ed-38"]["changed_on"] == "2026-12-19"


def test_pdf_fingerprints_raw_bytes():
    assert watch.fingerprint(b"%PDF-1", "application/pdf") != watch.fingerprint(b"%PDF-2", "application/pdf")
