import streamlit as st
import streamlit.components.v1 as components

from app import reader, recitation
from app.ui import audio_urls, ayah_audio, reciter_picker, setup

q, db = setup("Read & Listen", "🎧", sidebar_reciter=False)
st.title("🎧 Read & Listen")
st.caption("Read a whole surah, Mushaf page or juz as continuous text, listen with your chosen reciter, "
           "and memorize with ayah/range repetition, recite-back pauses and word hiding.")

ss = st.session_state
LIMITS = {"Surah": 114, "Mushaf page": 604, "Juz": 30}
ss.setdefault("read_kind", "Surah")
for kind in LIMITS:
    ss.setdefault(f"read_num_{kind}", 1)


def step(kind: str, delta: int) -> None:
    key = f"read_num_{kind}"
    ss[key] = min(LIMITS[kind], max(1, ss[key] + delta))


kind = st.radio("Read by", list(LIMITS), key="read_kind", horizontal=True)
fmt = {"Surah": lambda n: q.surah(n).label,
       "Mushaf page": lambda n: f"Page {n}",
       "Juz": lambda n: f"Juz {n}"}[kind]
with st.container(key="row-passage"):
    c2, c3, c4 = st.columns([6, 1, 1], vertical_alignment="bottom")
num = c2.selectbox(kind, range(1, LIMITS[kind] + 1), key=f"read_num_{kind}", format_func=fmt)
c3.button("◀", help=f"Previous {kind.lower()}", on_click=step, args=(kind, -1),
          use_container_width=True, disabled=num <= 1)
c4.button("▶", help=f"Next {kind.lower()}", on_click=step, args=(kind, 1),
          use_container_width=True, disabled=num >= LIMITS[kind])

if kind == "Surah":
    ayahs, api_kind = q.surah_ayahs(num), "surah"
elif kind == "Mushaf page":
    ayahs, api_kind = [a for a in q.ayahs if a.page == num], "page"
else:
    ayahs, api_kind = q.juz_ayahs(num), "juz"

reciter = reciter_picker(st)
urls = audio_urls(api_kind, num, reciter)
if not urls:
    st.warning("Couldn't reach the recitation API — using direct audio links instead. "
               "If audio doesn't play, try another reciter or check your internet connection.")
data = reader.build_data(q, ayahs, urls, lambda n: recitation.fallback_url(n, reciter),
                         ayah_audio(1, reciter))
components.html(reader.render_html(data), height=720, scrolling=False)

first, last = ayahs[0], ayahs[-1]
span = f"{first.ref}–{last.ref}"
b1, b2, _ = st.columns([2, 2, 3])
if b1.button("✅ Log this reading session", use_container_width=True):
    db.log_activity("reading", f"{kind} {num} ({span})")
    st.toast("Logged to your study activity")
if b2.button("🧠 Add these ayahs to memorization (learning)", use_container_width=True):
    memo = db.memorization()
    new = [(a.number, a.surah) for a in ayahs if a.number not in memo]
    if new:
        db.set_status(new, "learning")
    st.toast(f"{len(new)} ayah(s) added to your review queue" if new else "All of these are already tracked")
st.caption(f"Showing {len(ayahs)} ayahs ({span}). Audio: AlQuran.cloud / Islamic Network CDN · "
           f"reciter `{reciter}`. Your reciter choice applies on every page.")
