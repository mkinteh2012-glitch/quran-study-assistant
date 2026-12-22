import datetime as dt

import pytest

from app.quiz import QUIZ_TYPES, build_quiz
from app.quran_data import TOTAL_AYAHS, get_quran, normalize_arabic
from app.storage import SQLiteStorage, schedule, streak


@pytest.fixture(scope="module")
def q():
    return get_quran()


@pytest.fixture
def db():
    return SQLiteStorage(":memory:")


def test_dataset_complete(q):
    assert len(q.surahs) == 114
    assert len(q.ayahs) == TOTAL_AYAHS
    assert q.surah(2).ayah_count == 286
    assert [a.number for a in q.surah_ayahs(114)] == list(range(6231, 6237))


def test_bismillah_stripped_except_fatiha(q):
    bism = normalize_arabic("بسم الله الرحمن الرحيم")
    assert normalize_arabic(q.by_ref(1, 1).arabic) == bism
    assert not normalize_arabic(q.by_ref(2, 1).arabic).startswith("بسم")
    assert not normalize_arabic(q.by_ref(112, 1).arabic).startswith("بسم")
    # Surah An-Naml 27:30 contains the Bismillah mid-ayah and must keep it.
    assert bism in normalize_arabic(q.by_ref(27, 30).arabic)


def test_search(q):
    assert [a.ref for a in q.search("2:255")] == ["2:255"]
    assert len(q.search("1:1-7")) == 7
    assert q.search("999:1") == []
    assert any(a.ref == "2:153" for a in q.search("patience"))
    assert all(a.surah == 2 for a in q.search("patience", surah=2))
    assert any(a.surah == 55 for a in q.search("الرحمن"))


def test_daily_ayah_deterministic(q):
    d = dt.date(2026, 1, 1)
    assert q.daily_ayah(d) == q.daily_ayah(d)
    assert q.daily_ayah(d) != q.daily_ayah(d + dt.timedelta(days=1))


@pytest.mark.parametrize("kind", list(QUIZ_TYPES))
def test_quiz_questions_valid(q, kind):
    qs = build_quiz(q, q.surah_ayahs(55) + q.surah_ayahs(2), [kind], n=15, seed=1)
    assert qs
    for qn in qs:
        assert len(qn.options) == 4
        assert len(set(qn.options)) == 4, "options must be distinct"
        assert 0 <= qn.answer < 4


def test_single_surah_quiz_skips_surah_question(q):
    qs = build_quiz(q, q.surah_ayahs(67), list(QUIZ_TYPES), n=20, seed=3)
    assert qs and all(qn.kind != "surah" for qn in qs)
    assert build_quiz(q, q.surah_ayahs(67), ["surah"], n=5) == []


def test_storage_roundtrip(db):
    db.set_status([(1, 1), (2, 1)], "memorized")
    assert set(db.memorization()) == {1, 2}
    db.set_status([(2, 1)], "not started")
    assert set(db.memorization()) == {1}
    db.add_bookmark(255, "Ayat al-Kursi")
    assert db.is_bookmarked(255)
    db.update_note(255, "edited")
    assert db.bookmarks()[0]["note"] == "edited"
    db.remove_bookmark(255)
    assert not db.is_bookmarked(255)
    db.log_quiz("test", 8, 10)
    assert db.quiz_results()[0]["correct"] == 8


def test_review_schedules_future(db):
    db.set_status([(5, 1)], "learning")
    assert [r["ayah"] for r in db.due_reviews()] == [5]
    db.review(5, 2)
    assert db.due_reviews() == []
    assert db.memorization()[5]["status"] == "memorized"


def test_schedule_and_streak():
    assert schedule(2.5, 0, 0) == (2.3, 1)
    assert schedule(2.5, 4, 2)[1] == 10
    today = dt.date(2026, 5, 10)
    days = {"2026-05-10", "2026-05-09", "2026-05-08", "2026-05-05"}
    assert streak(days, today) == 3
    assert streak({"2026-05-09"}, today) == 1
    assert streak(set(), today) == 0


# ---- recitation & reader -----------------------------------------------------
from app import reader, recitation  # noqa: E402


def test_arabic_digits_and_fallback_url():
    assert recitation.arabic_digits(255) == "٢٥٥"
    assert recitation.fallback_url(1, "ar.husary").endswith("/ar.husary/1.mp3")


def test_reciters_fallback_when_offline(monkeypatch):
    def boom(*a, **k):
        raise recitation.requests.ConnectionError("offline")
    monkeypatch.setattr(recitation.requests, "get", boom)
    assert recitation.fetch_reciters() == recitation.FALLBACK_RECITERS
    assert recitation.fetch_audio("surah", 1, "ar.alafasy") == {}
    assert recitation.fetch_ayah_audio(5, "ar.husary") == recitation.fallback_url(5, "ar.husary")


def test_fetch_audio_parses_api(monkeypatch):
    class Resp:
        def raise_for_status(self): pass
        def json(self): return {"data": {"ayahs": [{"number": 8, "audio": "u8"}, {"number": 9, "audio": "u9"}]}}
    monkeypatch.setattr(recitation.requests, "get", lambda *a, **k: Resp())
    assert recitation.fetch_audio("surah", 2, "ar.husary") == {8: "u8", 9: "u9"}


def test_reader_html_contains_all_ayahs(q):
    ayahs = q.surah_ayahs(1)
    data = reader.build_data(q, ayahs, {1: "custom.mp3"}, lambda n: f"fb{n}.mp3", "bism.mp3")
    assert [i["au"] for i in data["items"][:2]] == ["custom.mp3", "fb2.mp3"]
    assert data["items"][6]["num"] == "٧"
    html = reader.render_html(data)
    assert "__DATA__" not in html and "fb7.mp3" in html


def test_pages_start_page_is_current():
    from scripts import build_pages
    root = build_pages.ROOT
    for name, text in build_pages.render().items():
        assert (root / name).read_text(encoding="utf-8") == text, "run: python scripts/build_pages.py"
    page = build_pages.render()["index.html"]
    for f in ["Dashboard.py", "data/quran.json", "app/reader.py", "pages/1_Read_and_Listen.py"]:
        assert f'"{f}"' in page and (root / f).exists()
    assert "__" not in page.replace("app/__init__.py", ""), "unfilled placeholder"
    assert "user_data.db" not in page and "secrets" not in page
    assert (root / ".nojekyll").exists()
