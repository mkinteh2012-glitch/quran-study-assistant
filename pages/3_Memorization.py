import pandas as pd
import streamlit as st

from app.storage import QUALITY, STATUSES
from app.ui import arabic, ayah_audio, current_reciter, setup

q, db = setup("Memorization", "🧠")
st.title("🧠 Memorization Tracker")

memo = db.memorization()
due = db.due_reviews()
track, review, practice = st.tabs(["📋 Track progress", f"🔁 Review ({len(due)} due)", "🙈 Practice (hide & recall)"])

# ---------------------------------------------------------------- Track
with track:
    surah_no = st.selectbox("Surah", range(1, 115), format_func=lambda n: q.surah(n).label,
                            index=113, key="track_surah")
    ayahs = q.surah_ayahs(surah_no)
    mem = sum(1 for a in ayahs if memo.get(a.number, {}).get("status") == "memorized")
    st.progress(mem / len(ayahs), text=f"{mem}/{len(ayahs)} ayahs memorized")

    with st.form("bulk"):
        st.markdown("**Update a range**")
        c1, c2, c3, c4 = st.columns([1, 1, 2, 1])
        start = c1.number_input("From ayah", 1, len(ayahs), 1)
        end = c2.number_input("To ayah", 1, len(ayahs), len(ayahs))
        status = c3.selectbox("Status", STATUSES, index=2)
        if c4.form_submit_button("Apply", use_container_width=True):
            lo, hi = sorted((int(start), int(end)))
            db.set_status([(a.number, a.surah) for a in ayahs[lo - 1:hi]], status)
            st.toast(f"Ayahs {lo}–{hi} marked as {status}")
            st.rerun()

    df = pd.DataFrame([{
        "Ayah": a.number_in_surah,
        "Status": memo.get(a.number, {}).get("status", "not started"),
        "Next review": memo.get(a.number, {}).get("next_review") or "",
        "Text": a.arabic,
        "Translation": a.english,
        "_id": a.number,
    } for a in ayahs])
    edited = st.data_editor(
        df, hide_index=True, use_container_width=True, key=f"editor-{surah_no}",
        column_order=["Ayah", "Status", "Next review", "Text", "Translation"],
        disabled=["Ayah", "Next review", "Text", "Translation"],
        column_config={"Status": st.column_config.SelectboxColumn(options=STATUSES, required=True),
                       "Text": st.column_config.TextColumn(width="large")},
    )
    changed = edited[edited["Status"] != df["Status"]]
    if len(changed):
        if st.button(f"💾 Save {len(changed)} change(s)", type="primary"):
            for st_value, group in changed.groupby("Status"):
                db.set_status([(int(i), surah_no) for i in group["_id"]], st_value)
            st.rerun()

# ---------------------------------------------------------------- Review
with review:
    st.caption("Spaced repetition: recite the ayah from memory, reveal it, then rate how well you knew it. "
               "Ayahs you know well come back less often.")
    if not due:
        st.success("🎉 No reviews due. Mark ayahs as *memorized* or *learning* to add them to your queue.")
    else:
        row = due[0]
        ayah = q.ayah(row["ayah"])
        s = q.surah(ayah.surah)
        st.markdown(f"**{s.english_name} {ayah.ref}** · reviewed {row['reviews']} time(s) · {len(due)} left today")
        words = ayah.arabic.split()
        arabic(" ".join(words[:3]) + (" …" if len(words) > 3 else ""))
        st.caption(f"Hint (translation): {ayah.english}")
        reveal_key = f"reveal-{ayah.number}"
        if not st.session_state.get(reveal_key):
            if st.button("👁 Reveal full ayah", type="primary"):
                st.session_state[reveal_key] = True
                st.rerun()
        else:
            with st.container(border=True):
                arabic(ayah.arabic)
            st.audio(ayah_audio(ayah.number, current_reciter()))
            with st.container(key="row-rating"):
                cols = st.columns(4)
            for col, (label, quality) in zip(cols, QUALITY.items()):
                if col.button(label, use_container_width=True, key=f"rate-{label}"):
                    db.review(ayah.number, quality)
                    st.session_state.pop(reveal_key, None)
                    st.rerun()

# ---------------------------------------------------------------- Practice
with practice:
    st.caption("Recite along: each ayah is hidden until you reveal it.")
    p_surah = st.selectbox("Surah", range(1, 115), format_func=lambda n: q.surah(n).label,
                           index=113, key="practice_surah")
    mode = st.radio("Show as a hint", ["Nothing", "First word", "Translation"], horizontal=True)
    for a in q.surah_ayahs(p_surah):
        with st.container(border=True, key=f"row-practice-{a.number}"):
            c1, c2 = st.columns([4, 1])
            shown = st.session_state.get(f"show-{a.number}", False)
            if shown:
                with c1:
                    arabic(a.arabic, small=True)
            else:
                hint = {"Nothing": "", "First word": a.arabic.split()[0] + " …",
                        "Translation": a.english}[mode]
                c1.markdown(f"**Ayah {a.number_in_surah}** {hint}")
            if c2.button("Hide" if shown else "Reveal", key=f"btn-{a.number}", use_container_width=True):
                st.session_state[f"show-{a.number}"] = not shown
                st.rerun()
