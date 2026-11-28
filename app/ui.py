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
</style>
"""


def setup(title: str, icon: str = "📖") -> tuple[Quran, Storage]:
    st.set_page_config(page_title=f"{title} · Quran Study Assistant", page_icon=icon, layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    reciter_picker()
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


def reciter_picker() -> str:
    """Sidebar reciter selector shared by every page (kept across page switches)."""
    options = reciters()
    ids = [r["identifier"] for r in options]
    labels = {r["identifier"]: recitation.reciter_label(r) for r in options}
    chosen = current_reciter()
    if chosen not in ids:
        chosen = recitation.DEFAULT_RECITER if recitation.DEFAULT_RECITER in ids else ids[0]

    def _save():
        st.session_state.reciter_choice = st.session_state._reciter_widget

    st.sidebar.selectbox("🎙️ Reciter", ids, index=ids.index(chosen), format_func=labels.get,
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
