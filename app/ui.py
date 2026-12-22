"""Shared Streamlit helpers: cached resources, styling and the ayah card."""
from __future__ import annotations

import html

import streamlit as st

from app import recitation
from app.quran_data import Ayah, Quran, get_quran
from app.storage import Storage, make_storage

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Amiri+Quran&display=swap');
.arabic { font-family: 'Amiri Quran', 'Traditional Arabic', serif; font-size: 1.9rem;
          line-height: 2.6; direction: rtl; text-align: right; }
.arabic-sm { font-family: 'Amiri Quran', 'Traditional Arabic', serif; font-size: 1.35rem;
             line-height: 2.2; direction: rtl; text-align: right; }
.translation { font-size: 1.05rem; color: var(--text-color); opacity: .85; }
.ref { font-size: .85rem; opacity: .65; }
.stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .75rem; margin-bottom: 1rem; }
.stat { border: 1px solid rgba(128,128,128,.25); border-radius: .6rem; padding: .6rem .85rem; }
.stat .k { font-size: .85rem; opacity: .7; }
.stat .v { font-size: 1.7rem; line-height: 1.3; }

/* Phones: Streamlit stacks every column below 640px. Tighten spacing, enlarge touch
   targets, and keep rows of small buttons (containers keyed "row-…") side by side. */
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding: 3.5rem .85rem 3rem; }
  h1 { font-size: 1.7rem !important; }
  h2, h3 { font-size: 1.25rem !important; }
  .arabic { font-size: 1.65rem; line-height: 2.3; }
  .arabic-sm { font-size: 1.4rem; }
  .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .5rem; }
  .stat { padding: .45rem .7rem; }
  .stat .v { font-size: 1.35rem; }
  .stButton button, .stFormSubmitButton button, .stDownloadButton button { min-height: 2.75rem; }
  .stTextInput input, .stTextArea textarea, .stNumberInput input { font-size: 16px; } /* stops iOS zoom */
  .stRadio [role="radiogroup"] label { min-height: 2.25rem; align-items: center; }
  [class*="st-key-row-"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; gap: .5rem; }
  [class*="st-key-row-"] [data-testid="stColumn"] { min-width: 0; }
  [class*="st-key-row-practice"] [data-testid="stColumn"]:last-child { flex: 0 0 6rem; }
}
</style>
"""


def setup(title: str, icon: str = "📖", sidebar_reciter: bool = True) -> tuple[Quran, Storage]:
    st.set_page_config(page_title=f"{title} · Quran Study Assistant", page_icon=icon, layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    if sidebar_reciter:
        reciter_picker(st.sidebar)
    return quran(), storage()


# ---- reciters -------------------------------------------------------------
@st.cache_data(ttl=24 * 3600, show_spinner=False)
def reciters() -> list[dict]:
    return recitation.fetch_reciters()


@st.cache_data(ttl=24 * 3600, show_spinner="Loading recitation…")
def audio_urls(kind: str, number: int, reciter: str) -> dict[int, str]:
    return recitation.fetch_audio(kind, number, reciter)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def ayah_audio(number: int, reciter: str) -> str:
    return recitation.fetch_ayah_audio(number, reciter)


def current_reciter() -> str:
    return st.session_state.get("reciter_choice", recitation.DEFAULT_RECITER)


def reciter_picker(where) -> str:
    """Reciter selector shared by every page (the choice is kept across page switches)."""
    options = reciters()
    ids = [r["identifier"] for r in options]
    labels = {r["identifier"]: recitation.reciter_label(r) for r in options}
    chosen = current_reciter()
    if chosen not in ids:
        chosen = recitation.DEFAULT_RECITER if recitation.DEFAULT_RECITER in ids else ids[0]

    def _save():
        st.session_state.reciter_choice = st.session_state._reciter_widget

    where.selectbox("🎙️ Reciter", ids, index=ids.index(chosen), format_func=labels.get,
                         key="_reciter_widget", on_change=_save)
    st.session_state.reciter_choice = chosen if "_reciter_widget" not in st.session_state         else st.session_state._reciter_widget
    return st.session_state.reciter_choice


@st.cache_resource(show_spinner="Loading the Quran…")
def quran() -> Quran:
    return get_quran()


@st.cache_resource
def storage() -> Storage:
    try:
        secrets = dict(st.secrets)
    except Exception:  # no secrets.toml
        secrets = {}
    return make_storage(secrets)


def stats(items: list[tuple[str, str]]) -> None:
    """Grid of headline numbers: three per row, two on phones."""
    cells = "".join(f'<div class="stat"><div class="k">{html.escape(k)}</div>'
                    f'<div class="v">{html.escape(v)}</div></div>' for k, v in items)
    st.markdown(f'<div class="stats">{cells}</div>', unsafe_allow_html=True)


def arabic(text: str, small: bool = False) -> None:
    cls = "arabic-sm" if small else "arabic"
    st.markdown(f'<div class="{cls}">{html.escape(text)}</div>', unsafe_allow_html=True)


def ayah_card(q: Quran, db: Storage, ayah: Ayah, key: str, audio: bool = False,
              small: bool = False) -> None:
    s = q.surah(ayah.surah)
    with st.container(border=True):
        arabic(ayah.arabic, small=small)
        st.markdown(f'<div class="translation">{html.escape(ayah.english)}</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([3, 1])
        c1.markdown(
            f'<span class="ref">{s.english_name} ({s.name}) · Ayah {ayah.ref} · Juz {ayah.juz} · Page {ayah.page}</span>',
            unsafe_allow_html=True,
        )
        marked = db.is_bookmarked(ayah.number)
        if c2.button("★ Saved" if marked else "☆ Save", key=f"bm-{key}-{ayah.number}",
                     use_container_width=True):
            if marked:
                db.remove_bookmark(ayah.number)
            else:
                db.add_bookmark(ayah.number)
                db.log_activity("bookmark", ayah.ref)
            st.rerun()
        if audio:
            st.audio(ayah_audio(ayah.number, current_reciter()))
