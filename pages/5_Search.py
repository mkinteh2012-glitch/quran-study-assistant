import streamlit as st

from app.ui import ayah_card, setup

q, db = setup("Search", "🔍")
st.title("🔍 Search the Quran")
st.caption("Search by English keywords (e.g. *patience*, *mercy forgiving*), Arabic text "
           "(with or without diacritics, e.g. *الصبر*), or a reference like *2:255* or *1:1-7*.")

c1, c2 = st.columns([3, 2])
query = c1.text_input("Search", placeholder="patience  ·  الرحمن  ·  2:255", label_visibility="collapsed")
surah_filter = c2.selectbox("Limit to surah", [None, *range(1, 115)],
                            format_func=lambda n: "All surahs" if n is None else q.surah(n).label,
                            label_visibility="collapsed")

with st.expander("Browse a whole surah instead"):
    browse = st.selectbox("Surah", [None, *range(1, 115)],
                          format_func=lambda n: "—" if n is None else q.surah(n).label, key="browse")

if browse:
    s = q.surah(browse)
    st.subheader(f"{s.english_name} ({s.name}) — {s.english_meaning} · {s.revelation_type} · {s.ayah_count} ayahs")
    results = q.surah_ayahs(browse)
elif query:
    results = q.search(query, surah=surah_filter)
    st.write(f"**{len(results)}** result(s){' (showing first 200)' if len(results) >= 200 else ''}")
    if results and st.session_state.get("last_logged_query") != query:
        db.log_activity("search", query)
        st.session_state.last_logged_query = query
else:
    results = []
    st.info("Type a word or reference above to start searching.")

PAGE = 20
pages = max(1, (len(results) + PAGE - 1) // PAGE)
page = st.number_input("Page", 1, pages, 1) if pages > 1 else 1
for a in results[(page - 1) * PAGE: page * PAGE]:
    ayah_card(q, db, a, key="search", small=True)
