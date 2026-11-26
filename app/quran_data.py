"""Loading, lookup and search over the local Quran dataset (data/quran.json)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "quran.json"
TOTAL_AYAHS = 6236
AUDIO_URL = "https://cdn.islamic.network/quran/audio/128/ar.alafasy/{number}.mp3"

# Arabic diacritics / Quranic annotation marks, tatweel and BOM.
_DIACRITICS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ﻿]")
_ALEF = re.compile("[آأإٱ]")  # آ أ إ ٱ -> ا


def normalize_arabic(text: str) -> str:
    text = _DIACRITICS.sub("", text)
    text = _ALEF.sub("ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")  # ى->ي, ة->ه
    return re.sub(r"\s+", " ", text).strip()


_BISMILLAH = normalize_arabic("بسم الله الرحمن الرحيم")


@dataclass(frozen=True)
class Ayah:
    number: int  # global 1..6236
    surah: int
    number_in_surah: int
    juz: int
    page: int
    arabic: str
    english: str

    @property
    def ref(self) -> str:
        return f"{self.surah}:{self.number_in_surah}"

    @property
    def audio_url(self) -> str:
        return AUDIO_URL.format(number=self.number)


@dataclass(frozen=True)
class Surah:
    number: int
    name: str
    english_name: str
    english_meaning: str
    revelation_type: str
    ayah_count: int

    @property
    def label(self) -> str:
        return f"{self.number}. {self.english_name} ({self.name}) — {self.ayah_count} ayahs"


class Quran:
    def __init__(self, path: Path = DATA_FILE):
        if not path.exists():
            raise FileNotFoundError(
                f"{path} not found. Run `python scripts/download_quran.py` first."
            )
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.surahs: list[Surah] = []
        self.ayahs: list[Ayah] = []
        for s in raw["surahs"]:
            self.surahs.append(
                Surah(
                    s["number"], s["name"], s["englishName"],
                    s["englishNameTranslation"], s["revelationType"], len(s["ayahs"]),
                )
            )
            for a in s["ayahs"]:
                text = a["arabic"].replace("﻿", "")
                if s["number"] != 1 and a["numberInSurah"] == 1:
                    words = text.split(" ")
                    if normalize_arabic(" ".join(words[:4])) == _BISMILLAH:
                        text = " ".join(words[4:])
                self.ayahs.append(
                    Ayah(a["number"], s["number"], a["numberInSurah"], a["juz"],
                         a["page"], text, a["english"])
                )
        self._norm = [normalize_arabic(a.arabic) for a in self.ayahs]
        self._lower = [a.english.lower() for a in self.ayahs]

    # ---- lookups -------------------------------------------------------
    def surah(self, number: int) -> Surah:
        return self.surahs[number - 1]

    def ayah(self, number: int) -> Ayah:
        return self.ayahs[number - 1]

    def surah_ayahs(self, surah: int) -> list[Ayah]:
        s = self.surahs[surah - 1]
        start = sum(x.ayah_count for x in self.surahs[: surah - 1])
        return self.ayahs[start : start + s.ayah_count]

    def by_ref(self, surah: int, ayah: int) -> Ayah | None:
        if not 1 <= surah <= 114:
            return None
        items = self.surah_ayahs(surah)
        return items[ayah - 1] if 1 <= ayah <= len(items) else None

    def juz_ayahs(self, juz: int) -> list[Ayah]:
        return [a for a in self.ayahs if a.juz == juz]

    # ---- daily ayah ----------------------------------------------------
    def daily_ayah(self, day: dt.date | None = None) -> Ayah:
        day = day or dt.date.today()
        digest = hashlib.sha256(day.isoformat().encode()).hexdigest()
        return self.ayah(int(digest, 16) % TOTAL_AYAHS + 1)

    # ---- search --------------------------------------------------------
    _REF = re.compile(r"^\s*(\d{1,3})\s*[:.]\s*(\d{1,3})(?:\s*-\s*(\d{1,3}))?\s*$")

    def search(self, query: str, surah: int | None = None, limit: int = 200) -> list[Ayah]:
        """Search by reference ("2:255", "1:1-7"), English keyword(s) or Arabic text."""
        query = query.strip()
        if not query:
            return []
        m = self._REF.match(query)
        if m:
            s, start, end = int(m[1]), int(m[2]), int(m[3] or m[2])
            return [a for a in (self.by_ref(s, n) for n in range(start, end + 1)) if a]

        is_arabic = bool(re.search("[؀-ۿ]", query))
        if is_arabic:
            terms = normalize_arabic(query).split()
            haystack = self._norm
        else:
            terms = query.lower().split()
            haystack = self._lower
        results = []
        for i, text in enumerate(haystack):
            a = self.ayahs[i]
            if surah and a.surah != surah:
                continue
            if all(t in text for t in terms):
                results.append(a)
                if len(results) >= limit:
                    break
        return results


@lru_cache(maxsize=1)
def get_quran() -> Quran:
    return Quran()
