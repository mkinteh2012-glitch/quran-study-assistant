"""Reciters and ayah audio from the AlQuran.cloud API (with offline fallbacks)."""
from __future__ import annotations

import requests

API = "https://api.alquran.cloud/v1"
CDN = "https://cdn.islamic.network/quran/audio/128/{reciter}/{number}.mp3"
DEFAULT_RECITER = "ar.alafasy"
TIMEOUT = 20

# Used when the API can't be reached.
FALLBACK_RECITERS = [
    {"identifier": "ar.alafasy", "englishName": "Alafasy", "name": "مشاري العفاسي", "language": "ar"},
    {"identifier": "ar.husary", "englishName": "Husary", "name": "محمود خليل الحصري", "language": "ar"},
    {"identifier": "ar.abdulsamad", "englishName": "Abdul Samad", "name": "عبد الباسط عبد الصمد", "language": "ar"},
    {"identifier": "ar.minshawi", "englishName": "Minshawi", "name": "محمد صديق المنشاوي", "language": "ar"},
]

_ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def arabic_digits(n: int | str) -> str:
    return str(n).translate(_ARABIC_DIGITS)


def fallback_url(number: int, reciter: str = DEFAULT_RECITER) -> str:
    return CDN.format(reciter=reciter, number=number)


def reciter_label(r: dict) -> str:
    label = f"{r['englishName']} ({r['name']})"
    if r["identifier"].endswith("-2"):
        label += " · alt. quality"
    if r.get("language", "ar") != "ar":
        label += f" · {r['language']} translation audio"
    return label


def fetch_reciters() -> list[dict]:
    """All verse-by-verse audio editions, Arabic reciters first."""
    try:
        resp = requests.get(f"{API}/edition", params={"format": "audio", "type": "versebyverse"},
                            timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()["data"]
    except (requests.RequestException, KeyError, ValueError):
        return FALLBACK_RECITERS
    keep = ("identifier", "englishName", "name", "language")
    reciters = [{k: r.get(k) or "" for k in keep} for r in data if r.get("identifier")]
    return sorted(reciters, key=lambda r: (r["language"] != "ar", r["englishName"].lower()))


def fetch_audio(kind: str, number: int, reciter: str) -> dict[int, str]:
    """Audio URLs keyed by global ayah number for a whole surah or Mushaf page.

    kind is "surah", "page" or "juz". Returns {} if the API can't be reached.
    """
    if kind not in ("surah", "page", "juz"):
        raise ValueError(kind)
    try:
        resp = requests.get(f"{API}/{kind}/{number}/{reciter}", timeout=TIMEOUT)
        resp.raise_for_status()
        ayahs = resp.json()["data"]["ayahs"]
    except (requests.RequestException, KeyError, ValueError):
        return {}
    return {a["number"]: a["audio"] for a in ayahs if a.get("audio")}


def fetch_ayah_audio(number: int, reciter: str) -> str:
    try:
        resp = requests.get(f"{API}/ayah/{number}/{reciter}", timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.json()["data"]["audio"] or fallback_url(number, reciter)
    except (requests.RequestException, KeyError, ValueError, TypeError):
        return fallback_url(number, reciter)
