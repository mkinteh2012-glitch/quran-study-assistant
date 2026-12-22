"""User data storage: memorization progress, bookmarks, quiz results and activity.

Two interchangeable backends:
  * SQLiteStorage   - default, local file data/user_data.db
  * SupabaseStorage - used automatically when SUPABASE_URL and SUPABASE_KEY are set
                      (env vars or .streamlit/secrets.toml). See docs/SUPABASE.md.
"""
from __future__ import annotations

import datetime as dt
import os
import sqlite3
import sys
from pathlib import Path
from typing import Protocol

# In the GitHub Pages build the app runs in the browser (WebAssembly) and /progress is
# persistent browser storage; see scripts/build_pages.py.
IN_BROWSER = sys.platform == "emscripten"
DB_FILE = (Path("/progress") if IN_BROWSER else
           Path(__file__).resolve().parent.parent / "data") / "user_data.db"

STATUSES = ["not started", "learning", "memorized"]
# Review ratings for spaced repetition.
QUALITY = {"Again": 0, "Hard": 1, "Good": 2, "Easy": 3}

SCHEMA = """
CREATE TABLE IF NOT EXISTS memorization (
    ayah        INTEGER PRIMARY KEY,
    surah       INTEGER NOT NULL,
    status      TEXT    NOT NULL,
    ease        REAL    NOT NULL DEFAULT 2.5,
    interval    REAL    NOT NULL DEFAULT 0,
    reviews     INTEGER NOT NULL DEFAULT 0,
    next_review TEXT,
    updated     TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS bookmarks (
    ayah    INTEGER PRIMARY KEY,
    note    TEXT    NOT NULL DEFAULT '',
    created TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS quiz_results (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    taken     TEXT    NOT NULL,
    quiz_type TEXT    NOT NULL,
    correct   INTEGER NOT NULL,
    total     INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS activity (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    day    TEXT NOT NULL,
    kind   TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
"""


def today() -> str:
    return dt.date.today().isoformat()


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def schedule(ease: float, interval: float, quality: int) -> tuple[float, float]:
    """Simplified SM-2. Returns (new_ease, new_interval_days)."""
    if quality == 0:  # Again
        return max(1.3, ease - 0.2), 1
    if quality == 1:  # Hard
        return max(1.3, ease - 0.15), max(1, round(interval * 1.2, 1))
    base = 1 if interval < 1 else interval * ease
    if quality == 3:  # Easy
        return ease + 0.15, round(max(4, base * 1.3), 1)
    return ease, round(max(1, base), 1)  # Good


def streak(days: set[str], ref: dt.date | None = None) -> int:
    """Consecutive active days ending today (or yesterday, if today not yet active)."""
    ref = ref or dt.date.today()
    if ref.isoformat() not in days:
        ref -= dt.timedelta(days=1)
    count = 0
    while ref.isoformat() in days:
        count += 1
        ref -= dt.timedelta(days=1)
    return count


class Storage(Protocol):
    backend: str
    def memorization(self) -> dict[int, dict]: ...
    def set_status(self, ayahs: list[tuple[int, int]], status: str) -> None: ...
    def review(self, ayah: int, quality: int) -> None: ...
    def due_reviews(self, on: str | None = None) -> list[dict]: ...
    def bookmarks(self) -> list[dict]: ...
    def is_bookmarked(self, ayah: int) -> bool: ...
    def add_bookmark(self, ayah: int, note: str = "") -> None: ...
    def update_note(self, ayah: int, note: str) -> None: ...
    def remove_bookmark(self, ayah: int) -> None: ...
    def log_quiz(self, quiz_type: str, correct: int, total: int) -> None: ...
    def quiz_results(self) -> list[dict]: ...
    def log_activity(self, kind: str, detail: str = "") -> None: ...
    def activity(self) -> list[dict]: ...


# ---------------------------------------------------------------------------
class SQLiteStorage:
    backend = "SQLite"

    def __init__(self, path: Path | str = DB_FILE):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def _rows(self, sql: str, args: tuple = ()) -> list[dict]:
        return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def _exec(self, sql: str, args: tuple = ()) -> None:
        with self.conn:
            self.conn.execute(sql, args)

    # memorization
    def memorization(self) -> dict[int, dict]:
        return {r["ayah"]: r for r in self._rows("SELECT * FROM memorization")}

    def set_status(self, ayahs, status):
        with self.conn:
            for ayah, surah in ayahs:
                if status == "not started":
                    self.conn.execute("DELETE FROM memorization WHERE ayah=?", (ayah,))
                    continue
                nxt = (dt.date.today() + dt.timedelta(days=1)).isoformat() if status == "memorized" else today()
                self.conn.execute(
                    """INSERT INTO memorization (ayah, surah, status, next_review, updated)
                       VALUES (?,?,?,?,?)
                       ON CONFLICT(ayah) DO UPDATE SET status=excluded.status,
                         next_review=COALESCE(memorization.next_review, excluded.next_review),
                         updated=excluded.updated""",
                    (ayah, surah, status, nxt, now()),
                )
        self.log_activity("memorization", f"{len(ayahs)} ayahs -> {status}")

    def review(self, ayah, quality):
        row = self.conn.execute("SELECT * FROM memorization WHERE ayah=?", (ayah,)).fetchone()
        if not row:
            return
        ease, interval = schedule(row["ease"], row["interval"], quality)
        nxt = (dt.date.today() + dt.timedelta(days=int(round(interval)))).isoformat()
        status = "learning" if quality == 0 else "memorized"
        self._exec(
            """UPDATE memorization SET ease=?, interval=?, reviews=reviews+1,
               next_review=?, status=?, updated=? WHERE ayah=?""",
            (ease, interval, nxt, status, now(), ayah),
        )
        self.log_activity("review", str(ayah))

    def due_reviews(self, on=None):
        return self._rows(
            "SELECT * FROM memorization WHERE next_review <= ? ORDER BY next_review, ayah",
            (on or today(),),
        )

    # bookmarks
    def bookmarks(self):
        return self._rows("SELECT * FROM bookmarks ORDER BY created DESC")

    def is_bookmarked(self, ayah):
        return self.conn.execute("SELECT 1 FROM bookmarks WHERE ayah=?", (ayah,)).fetchone() is not None

    def add_bookmark(self, ayah, note=""):
        self._exec("INSERT OR IGNORE INTO bookmarks (ayah, note, created) VALUES (?,?,?)", (ayah, note, now()))

    def update_note(self, ayah, note):
        self._exec("UPDATE bookmarks SET note=? WHERE ayah=?", (note, ayah))

    def remove_bookmark(self, ayah):
        self._exec("DELETE FROM bookmarks WHERE ayah=?", (ayah,))

    # quizzes & activity
    def log_quiz(self, quiz_type, correct, total):
        self._exec("INSERT INTO quiz_results (taken, quiz_type, correct, total) VALUES (?,?,?,?)",
                   (now(), quiz_type, correct, total))
        self.log_activity("quiz", f"{quiz_type} {correct}/{total}")

    def quiz_results(self):
        return self._rows("SELECT * FROM quiz_results ORDER BY taken")

    def log_activity(self, kind, detail=""):
        self._exec("INSERT INTO activity (day, kind, detail) VALUES (?,?,?)", (today(), kind, detail))

    def activity(self):
        return self._rows("SELECT * FROM activity ORDER BY id")


# ---------------------------------------------------------------------------
class SupabaseStorage:
    """Same interface, backed by Supabase Postgres (tables from docs/supabase_schema.sql)."""

    backend = "Supabase"

    def __init__(self, url: str, key: str):
        from supabase import create_client

        self.db = create_client(url, key)

    def _t(self, name):
        return self.db.table(name)

    def memorization(self):
        return {r["ayah"]: r for r in self._t("memorization").select("*").execute().data}

    def set_status(self, ayahs, status):
        ids = [a for a, _ in ayahs]
        if status == "not started":
            if ids:
                self._t("memorization").delete().in_("ayah", ids).execute()
        else:
            existing = {r["ayah"]: r for r in
                        self._t("memorization").select("ayah,next_review").in_("ayah", ids).execute().data} if ids else {}
            nxt = (dt.date.today() + dt.timedelta(days=1)).isoformat() if status == "memorized" else today()
            rows = [{"ayah": a, "surah": s, "status": status,
                     "next_review": (existing.get(a) or {}).get("next_review") or nxt,
                     "updated": now()} for a, s in ayahs]
            if rows:
                self._t("memorization").upsert(rows).execute()
        self.log_activity("memorization", f"{len(ayahs)} ayahs -> {status}")

    def review(self, ayah, quality):
        data = self._t("memorization").select("*").eq("ayah", ayah).execute().data
        if not data:
            return
        row = data[0]
        ease, interval = schedule(row["ease"], row["interval"], quality)
        nxt = (dt.date.today() + dt.timedelta(days=int(round(interval)))).isoformat()
        self._t("memorization").update({
            "ease": ease, "interval": interval, "reviews": row["reviews"] + 1,
            "next_review": nxt, "status": "learning" if quality == 0 else "memorized",
            "updated": now(),
        }).eq("ayah", ayah).execute()
        self.log_activity("review", str(ayah))

    def due_reviews(self, on=None):
        return (self._t("memorization").select("*").lte("next_review", on or today())
                .order("next_review").order("ayah").execute().data)

    def bookmarks(self):
        return self._t("bookmarks").select("*").order("created", desc=True).execute().data

    def is_bookmarked(self, ayah):
        return bool(self._t("bookmarks").select("ayah").eq("ayah", ayah).execute().data)

    def add_bookmark(self, ayah, note=""):
        self._t("bookmarks").upsert({"ayah": ayah, "note": note, "created": now()},
                                    ignore_duplicates=True).execute()

    def update_note(self, ayah, note):
        self._t("bookmarks").update({"note": note}).eq("ayah", ayah).execute()

    def remove_bookmark(self, ayah):
        self._t("bookmarks").delete().eq("ayah", ayah).execute()

    def log_quiz(self, quiz_type, correct, total):
        self._t("quiz_results").insert({"taken": now(), "quiz_type": quiz_type,
                                        "correct": correct, "total": total}).execute()
        self.log_activity("quiz", f"{quiz_type} {correct}/{total}")

    def quiz_results(self):
        return self._t("quiz_results").select("*").order("taken").execute().data

    def log_activity(self, kind, detail=""):
        self._t("activity").insert({"day": today(), "kind": kind, "detail": detail}).execute()

    def activity(self):
        return self._t("activity").select("*").order("id").execute().data


def make_storage(secrets: dict | None = None) -> Storage:
    secrets = secrets or {}
    url = secrets.get("SUPABASE_URL") or os.getenv("SUPABASE_URL")
    key = secrets.get("SUPABASE_KEY") or os.getenv("SUPABASE_KEY")
    if url and key:
        return SupabaseStorage(url, key)
    return SQLiteStorage()
