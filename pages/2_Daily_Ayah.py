import datetime as dt
import random

import streamlit as st

from app.ui import ayah_card, setup

q, db = setup("Daily Ayah", "🌅")
st.title("🌅 Daily Ayah")
st.caption("A new ayah every day, the same for everyone on that date. Listen, reflect, and bookmark.")

c1, c2 = st.columns([2, 1])
day = c1.date_input("Date", value=dt.date.today(), max_value=dt.date.today())
if c2.button("🎲 Show me a random ayah", use_container_width=True):
    st.session_state.random_ayah = random.randint(1, len(q.ayahs))
if day != dt.date.today():
    st.session_state.pop("random_ayah", None)

ayah = q.ayah(st.session_state["random_ayah"]) if "random_ayah" in st.session_state else q.daily_ayah(day)
s = q.surah(ayah.surah)
st.subheader(f"{s.english_name} — “{s.english_meaning}” · {ayah.ref}")
ayah_card(q, db, ayah, key="daily", audio=True)

if st.button("✅ I've read and reflected on this ayah"):
    db.log_activity("daily_ayah", ayah.ref)
    st.success("Logged to your study activity. Keep the streak going!")

with st.expander("Context: surrounding ayahs"):
    for n in (ayah.number - 1, ayah.number + 1):
        if 1 <= n <= len(q.ayahs) and q.ayah(n).surah == ayah.surah:
            ayah_card(q, db, q.ayah(n), key="ctx", small=True)

with st.expander("Reflection notes"):
    note = st.text_area("Write a reflection — it will be saved with a bookmark of this ayah.")
    if st.button("Save reflection") and note.strip():
        db.add_bookmark(ayah.number)
        db.update_note(ayah.number, note.strip())
        st.success("Saved to Bookmarks.")
