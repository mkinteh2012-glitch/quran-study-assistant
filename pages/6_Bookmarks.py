import pandas as pd
import streamlit as st

from app.ui import arabic, setup

q, db = setup("Bookmarks", "⭐")
st.title("⭐ Bookmarks & Notes")

bms = db.bookmarks()
if not bms:
    st.info("No bookmarks yet. Use the ☆ Bookmark button on any ayah (Daily Ayah, Search, Quiz).")
    st.stop()

filt = st.text_input("Filter bookmarks", placeholder="surah name, reference or note text")
export = []
for bm in bms:
    a = q.ayah(bm["ayah"])
    s = q.surah(a.surah)
    haystack = f"{s.english_name} {a.ref} {bm['note']} {a.english}".lower()
    if filt and filt.lower() not in haystack:
        continue
    export.append({"reference": a.ref, "surah": s.english_name, "arabic": a.arabic,
                   "english": a.english, "note": bm["note"], "saved": bm["created"]})
    with st.container(border=True):
        st.markdown(f"**{s.english_name} {a.ref}** · saved {bm['created'][:10]}")
        arabic(a.arabic, small=True)
        st.write(a.english)
        c1, c2, c3 = st.columns([6, 1, 1])
        note = c1.text_input("Note", value=bm["note"], key=f"note-{a.number}", label_visibility="collapsed",
                             placeholder="Add a note or reflection…")
        if c2.button("Save", key=f"save-{a.number}", use_container_width=True):
            db.update_note(a.number, note)
            st.toast("Note saved")
        if c3.button("Remove", key=f"rm-{a.number}", use_container_width=True):
            db.remove_bookmark(a.number)
            st.rerun()

if export:
    st.download_button("⬇ Export bookmarks (CSV)", pd.DataFrame(export).to_csv(index=False).encode("utf-8-sig"),
                       "quran_bookmarks.csv", "text/csv")
