import datetime as dt

from nurse_compass.build import build_site, search_index, with_synonyms
from nurse_compass.loader import DEFAULT_CONTENT_DIR, load_guide


def test_build_writes_every_page(tmp_path):
    guide = load_guide(DEFAULT_CONTENT_DIR)
    out = tmp_path / "site"
    pages = build_site(guide, out, today=dt.date(2026, 12, 19))
    assert (out / "index.html").exists()
    assert (out / "assets" / "style.css").exists()
    assert (out / "assets" / "search-index.js").read_text().startswith("window.SEARCH_INDEX")
    assert len(pages) == 8 + 1 + len(guide.family) + len(guide.topics)
    for topic in guide.topics:
        html = (out / "topics" / f"{topic.id}.html").read_text()
        for req in topic.requirements:
            assert f'id="{req.id}"' in html


def test_pages_link_assets_relative_to_their_folder(tmp_path):
    guide = load_guide(DEFAULT_CONTENT_DIR)
    build_site(guide, tmp_path, today=dt.date(2026, 12, 19))
    assert 'href="assets/style.css"' in (tmp_path / "index.html").read_text()
    topic_html = (tmp_path / "topics" / f"{guide.topics[0].id}.html").read_text()
    assert 'href="../assets/style.css"' in topic_html


def test_html_is_escaped(tmp_path):
    guide = load_guide(DEFAULT_CONTENT_DIR)
    guide.topics[0].requirements[0].title = "<script>alert(1)</script>"
    build_site(guide, tmp_path, today=dt.date(2026, 12, 19))
    html = (tmp_path / "topics" / f"{guide.topics[0].id}.html").read_text()
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html


def test_family_pages_have_language_and_direction(tmp_path):
    guide = load_guide(DEFAULT_CONTENT_DIR)
    build_site(guide, tmp_path, today=dt.date(2026, 12, 19))
    assert (tmp_path / "family" / "index.html").exists()
    for fam in guide.family:
        html = (tmp_path / "family" / f"{fam.code}.html").read_text(encoding="utf-8")
        assert f'<html lang="{fam.code}">' in html
        assert f'dir="{fam.dir}"' in html
        for section in fam.sections:
            assert f'id="{section.id}"' in html


def test_workflow_page_embeds_safe_data(tmp_path):
    import json, re
    guide = load_guide(DEFAULT_CONTENT_DIR)
    build_site(guide, tmp_path, today=dt.date(2026, 12, 19))
    html = (tmp_path / "workflow.html").read_text(encoding="utf-8")
    raw = re.search(r'<script type="application/json" id="wf-data">(.*?)</script>', html, re.S).group(1)
    data = json.loads(raw)
    assert len(data["stages"]) == len(guide.categories())
    assert sum(len(s["rules"]) for s in data["stages"]) == len(guide.requirements)
    assert [f["code"] for f in data["family"]][0] == "en"


def test_planner_page_and_template(tmp_path):
    guide = load_guide(DEFAULT_CONTENT_DIR)
    build_site(guide, tmp_path, today=dt.date(2026, 12, 19))
    assert "planner.js" in (tmp_path / "planner.html").read_text()
    template = (tmp_path / "assets" / "school-calendar-template.csv").read_text().splitlines()
    assert template[0] == "type,start_date,end_date,name"
    types = {line.split(",")[0] for line in template[1:]}
    assert {"first_day", "last_day", "holiday", "break"} <= types


def test_search_index_finds_everyday_words():
    guide = load_guide(DEFAULT_CONTENT_DIR)
    index = {e["id"]: e for e in search_index(guide)}
    stock_epi = next(e for e in index.values() if e["title"].startswith("Unassigned epinephrine"))
    assert "EpiPen" in stock_epi["heading"]
    assert all(r.short in index[r.id]["short"] for r in guide.requirements)


def test_synonyms_are_added_only_when_a_word_of_the_group_is_present():
    groups = [["vaccine", "shots"]]
    assert with_synonyms("Check vaccines", groups) == "Check vaccines vaccine shots"
    assert with_synonyms("Check lice", groups) == "Check lice"
