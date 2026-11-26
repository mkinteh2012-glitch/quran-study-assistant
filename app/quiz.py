"""Quiz question generators."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from app.quran_data import Ayah, Quran, normalize_arabic

QUIZ_TYPES = {
    "surah": "Which surah is this ayah from?",
    "next": "Which ayah comes next?",
    "missing": "Fill in the missing word",
    "translation": "Choose the correct translation",
}


@dataclass
class Question:
    kind: str
    prompt: str
    ayah: Ayah
    options: list[str]
    answer: int
    arabic: str = ""          # Arabic text shown in the question (may contain a blank)
    english: str = ""         # English text shown in the question
    options_rtl: bool = False  # options are Arabic text
    meta: dict = field(default_factory=dict)

    @property
    def correct_option(self) -> str:
        return self.options[self.answer]


def _shuffle(correct: str, distractors: list[str], rng: random.Random) -> tuple[list[str], int]:
    opts = [correct] + distractors
    rng.shuffle(opts)
    return opts, opts.index(correct)


def q_surah(q: Quran, ayah: Ayah, rng: random.Random) -> Question:
    s = q.surah(ayah.surah)
    others = rng.sample([x for x in q.surahs if x.number != s.number], 3)
    fmt = lambda x: f"{x.number}. {x.english_name} ({x.name})"
    opts, ans = _shuffle(fmt(s), [fmt(x) for x in others], rng)
    return Question("surah", QUIZ_TYPES["surah"], ayah, opts, ans,
                    arabic=ayah.arabic, english=ayah.english)


def q_next(q: Quran, ayah: Ayah, rng: random.Random) -> Question | None:
    if ayah.number >= len(q.ayahs) or q.ayah(ayah.number + 1).surah != ayah.surah:
        return None
    nxt = q.ayah(ayah.number + 1)
    # Unique texts only (some ayahs repeat verbatim, e.g. in Surah Ar-Rahman).
    pool = list({a.arabic for a in q.surah_ayahs(ayah.surah)} - {nxt.arabic})
    if len(pool) < 3:
        pool = list({a.arabic for a in rng.sample(q.ayahs, 20)} - {nxt.arabic})
    pool.sort()
    opts, ans = _shuffle(nxt.arabic, rng.sample(pool, 3), rng)
    return Question("next", QUIZ_TYPES["next"], ayah, opts, ans, arabic=ayah.arabic,
                    english=ayah.english, options_rtl=True, meta={"next_ref": nxt.ref})


def q_missing(q: Quran, ayah: Ayah, rng: random.Random) -> Question | None:
    words = ayah.arabic.split()
    candidates = [i for i, w in enumerate(words) if len(normalize_arabic(w)) >= 3]
    if len(words) < 3 or not candidates:
        return None
    idx = rng.choice(candidates)
    correct = words[idx]
    seen = {normalize_arabic(correct)}
    distractors: list[str] = []
    pool = q.surah_ayahs(ayah.surah) + rng.sample(q.ayahs, 30)
    rng.shuffle(pool)
    for a in pool:
        for w in a.arabic.split():
            n = normalize_arabic(w)
            if len(n) >= 3 and n not in seen:
                seen.add(n)
                distractors.append(w)
                break
        if len(distractors) == 3:
            break
    blanked = " ".join("______" if i == idx else w for i, w in enumerate(words))
    opts, ans = _shuffle(correct, distractors, rng)
    return Question("missing", QUIZ_TYPES["missing"], ayah, opts, ans, arabic=blanked,
                    english=ayah.english, options_rtl=True)


def q_translation(q: Quran, ayah: Ayah, rng: random.Random) -> Question:
    others = rng.sample([a for a in q.ayahs if a.number != ayah.number], 3)
    opts, ans = _shuffle(ayah.english, [a.english for a in others], rng)
    return Question("translation", QUIZ_TYPES["translation"], ayah, opts, ans, arabic=ayah.arabic)


GENERATORS = {"surah": q_surah, "next": q_next, "missing": q_missing, "translation": q_translation}


def build_quiz(q: Quran, pool: list[Ayah], kinds: list[str], n: int = 10,
               seed: int | None = None) -> list[Question]:
    """Build up to n questions, picking ayahs from `pool` and types from `kinds`."""
    rng = random.Random(seed)
    if len({a.surah for a in pool}) == 1:
        # "Which surah?" would give the answer away when every ayah is from one surah.
        kinds = [k for k in kinds if k != "surah"]
    if not pool or not kinds:
        return []
    questions: list[Question] = []
    attempts = 0
    used: set[tuple[str, int]] = set()
    while len(questions) < n and attempts < n * 20:
        attempts += 1
        ayah = rng.choice(pool)
        kind = rng.choice(kinds)
        if (kind, ayah.number) in used:
            continue
        qn = GENERATORS[kind](q, ayah, rng)
        if qn:
            used.add((kind, ayah.number))
            questions.append(qn)
    return questions
