"""Download the full Quran (Arabic Uthmani + English Sahih International)
from the public AlQuran.cloud API and save it as a compact local dataset.

Usage:
    python scripts/download_quran.py

Output: data/quran.json
"""
from __future__ import annotations

import json
from pathlib import Path

import requests

API = "https://api.alquran.cloud/v1/quran/{edition}"
EDITIONS = {"arabic": "quran-uthmani", "english": "en.sahih"}
OUT = Path(__file__).resolve().parent.parent / "data" / "quran.json"


def fetch(edition: str) -> list[dict]:
    resp = requests.get(API.format(edition=edition), timeout=120)
    resp.raise_for_status()
    return resp.json()["data"]["surahs"]


def main() -> None:
    print("Downloading Arabic text...")
    arabic = fetch(EDITIONS["arabic"])
    print("Downloading English translation...")
    english = fetch(EDITIONS["english"])

    surahs = []
    for ar, en in zip(arabic, english):
        ayahs = []
        for a, e in zip(ar["ayahs"], en["ayahs"]):
            ayahs.append(
                {
                    "number": a["number"],  # global number 1..6236
                    "numberInSurah": a["numberInSurah"],
                    "juz": a["juz"],
                    "page": a["page"],
                    "arabic": a["text"],
                    "english": e["text"],
                }
            )
        surahs.append(
            {
                "number": ar["number"],
                "name": ar["name"],
                "englishName": ar["englishName"],
                "englishNameTranslation": ar["englishNameTranslation"],
                "revelationType": ar["revelationType"],
                "ayahs": ayahs,
            }
        )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"surahs": surahs}, ensure_ascii=False), encoding="utf-8")
    total = sum(len(s["ayahs"]) for s in surahs)
    print(f"Saved {len(surahs)} surahs / {total} ayahs to {OUT}")


if __name__ == "__main__":
    main()
