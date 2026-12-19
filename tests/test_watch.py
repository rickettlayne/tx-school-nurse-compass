import datetime as dt

from nurse_compass import watch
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


def test_report_and_lock_update():
    today = dt.date(2026, 12, 19)
    results = watch.check_sources([SRC], {"ed-38": {"fingerprint": "old"}}, fake_fetcher(PAGE))
    report = watch.report_markdown(results, today)
    assert "Education Code ch. 38" in report and "medication" in report
    lock = watch.updated_lock({}, results, today)
    assert lock["ed-38"]["changed_on"] == "2026-12-19"


def test_pdf_fingerprints_raw_bytes():
    assert watch.fingerprint(b"%PDF-1", "application/pdf") != watch.fingerprint(b"%PDF-2", "application/pdf")
