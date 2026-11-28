"""AI Quran Study Assistant - Learning Dashboard (home page).

Run with:  streamlit run Dashboard.py
"""
import streamlit as st

from app import charts
from app.quran_data import TOTAL_AYAHS
from app.storage import streak
from app.ui import arabic, setup

q, db = setup("Dashboard", "📊")

st.title("📖 Quran Study Assistant")
st.caption("Your learning dashboard — memorization progress, reviews, quizzes and activity.")

memo = db.memorization()
activity = db.activity()
results = db.quiz_results()
due = db.due_reviews()
bookmarks = db.bookmarks()

memorized = [a for a, r in memo.items() if r["status"] == "memorized"]
learning = [a for a, r in memo.items() if r["status"] == "learning"]
mem_set = set(memorized)
surahs_done = sum(1 for s in q.surahs
                  if all(a.number in mem_set for a in q.surah_ayahs(s.number)))
answered = sum(r["total"] for r in results)
accuracy = f"{100 * sum(r['correct'] for r in results) / answered:.0f}%" if answered else "—"

c = st.columns(3) + st.columns(3)
c[0].metric("Ayahs memorized", f"{len(memorized):,}", help=f"out of {TOTAL_AYAHS:,}")
c[1].metric("Quran memorized", f"{100 * len(memorized) / TOTAL_AYAHS:.2f}%")
c[2].metric("Surahs completed", surahs_done)
c[3].metric("Currently learning", len(learning))
c[4].metric("Study streak", f"{streak({r['day'] for r in activity})} days")
c[5].metric("Quiz accuracy", accuracy, help=f"{answered} questions answered")

st.plotly_chart(charts.juz_progress(memo, {a.number: a.juz for a in q.ayahs}),
                use_container_width=True)

left, right = st.columns([3, 2])
with left:
    with st.container(border=True):
        st.subheader("🌅 Today's ayah")
        ayah = q.daily_ayah()
        arabic(ayah.arabic, small=True)
        st.write(ayah.english)
        st.caption(f"{q.surah(ayah.surah).english_name} {ayah.ref}")
        st.page_link("pages/2_Daily_Ayah.py", label="Open daily ayah →")
with right:
    with st.container(border=True):
        st.subheader("🔁 Reviews due")
        st.write(f"**{len(due)}** ayah(s) due for review today · **{len(bookmarks)}** bookmarks")
        st.page_link("pages/3_Memorization.py", label="Go to memorization →")

left, right = st.columns(2)
with left:
    st.plotly_chart(charts.activity_chart(activity), use_container_width=True)
with right:
    if results:
        st.plotly_chart(charts.quiz_chart(results), use_container_width=True)
    else:
        with st.container(border=True):
            st.subheader("Quiz scores")
            st.info("No quizzes taken yet.")
            st.page_link("pages/4_Quiz.py", label="Take your first quiz →")

if memo:
    with st.expander("Progress by surah (table)"):
        rows = []
        for s in q.surahs:
            m = sum(1 for a in q.surah_ayahs(s.number) if memo.get(a.number, {}).get("status") == "memorized")
            l = sum(1 for a in q.surah_ayahs(s.number) if memo.get(a.number, {}).get("status") == "learning")
            if m or l:
                rows.append({"Surah": f"{s.number}. {s.english_name}", "Ayahs": s.ayah_count,
                             "Memorized": m, "Learning": l, "Progress": m / s.ayah_count})
        st.dataframe(rows, hide_index=True, use_container_width=True,
                     column_config={"Progress": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1)})

st.sidebar.caption(f"Storage backend: **{db.backend}**")
