import streamlit as st

from app.quiz import QUIZ_TYPES, build_quiz
from app.ui import arabic, setup

q, db = setup("Quiz", "📝")
st.title("📝 Quizzes")

ss = st.session_state


def reset():
    for k in ("quiz", "qi", "answers", "checked", "logged"):
        ss.pop(k, None)


# ---------------------------------------------------------------- setup
if "quiz" not in ss:
    st.caption("Test your knowledge of surahs, ayah order, wording and meaning.")
    with st.form("setup"):
        scope = st.radio("Questions from", ["A surah", "A juz", "My memorized ayahs", "The whole Quran"],
                         horizontal=True)
        c1, c2 = st.columns(2)
        surah_no = c1.selectbox("Surah (if 'A surah')", range(1, 115), index=66,
                                format_func=lambda n: q.surah(n).label)
        juz_no = c2.selectbox("Juz (if 'A juz')", range(1, 31), index=29)
        kinds = st.multiselect("Question types", list(QUIZ_TYPES), default=list(QUIZ_TYPES),
                               format_func=QUIZ_TYPES.get)
        n = st.slider("Number of questions", 5, 30, 10)
        go = st.form_submit_button("Start quiz", type="primary")
    if go:
        if scope == "A surah":
            pool = q.surah_ayahs(surah_no)
        elif scope == "A juz":
            pool = q.juz_ayahs(juz_no)
        elif scope == "My memorized ayahs":
            pool = [q.ayah(a) for a, r in db.memorization().items() if r["status"] != "not started"]
        else:
            pool = q.ayahs
        questions = build_quiz(q, pool, kinds, n)
        if not questions:
            st.warning("Couldn't build questions from that selection — mark some ayahs in the "
                       "Memorization tracker, pick a different scope, or add more question types "
                       "(“Which surah?” is skipped when all ayahs come from one surah).")
        else:
            ss.quiz, ss.qi, ss.answers, ss.checked = questions, 0, {}, False
            ss.quiz_label = f"{scope}" + (f" ({q.surah(surah_no).english_name})" if scope == "A surah"
                                          else f" (Juz {juz_no})" if scope == "A juz" else "")
            st.rerun()
    st.stop()

# ---------------------------------------------------------------- running
quiz = ss.quiz
if ss.qi < len(quiz):
    qn = quiz[ss.qi]
    st.progress(ss.qi / len(quiz), text=f"Question {ss.qi + 1} of {len(quiz)} · {ss.quiz_label}")
    st.subheader(qn.prompt)
    if qn.arabic:
        with st.container(border=True):
            arabic(qn.arabic)
    if qn.english and qn.kind in ("surah", "missing"):
        st.caption(qn.english)

    labels = [f"{chr(65 + i)}" for i in range(len(qn.options))]
    if qn.options_rtl:
        for lab, opt in zip(labels, qn.options):
            st.markdown(f"**{lab}.**")
            arabic(opt, small=True)
        choice = st.radio("Your answer", labels, horizontal=True, index=None, disabled=ss.checked,
                          key=f"ans-{ss.qi}")
        picked = labels.index(choice) if choice else None
    else:
        choice = st.radio("Your answer", list(range(len(qn.options))), index=None,
                          format_func=lambda i: f"{labels[i]}. {qn.options[i]}",
                          disabled=ss.checked, key=f"ans-{ss.qi}")
        picked = choice

    if not ss.checked:
        if st.button("Check answer", type="primary", disabled=picked is None):
            ss.answers[ss.qi] = picked
            ss.checked = True
            st.rerun()
    else:
        s = q.surah(qn.ayah.surah)
        where = f"{s.english_name} {qn.ayah.ref}"
        if ss.answers[ss.qi] == qn.answer:
            st.success(f"✅ Correct! ({where})")
        else:
            st.error(f"❌ The correct answer is **{labels[qn.answer]}**. ({where})")
        if qn.kind == "missing":
            arabic(qn.ayah.arabic, small=True)
        if st.button("Next question →" if ss.qi + 1 < len(quiz) else "See results →", type="primary"):
            ss.qi += 1
            ss.checked = False
            st.rerun()
    if st.button("Quit quiz"):
        reset()
        st.rerun()
    st.stop()

# ---------------------------------------------------------------- results
correct = sum(1 for i, qn in enumerate(quiz) if ss.answers.get(i) == qn.answer)
if not ss.get("logged"):
    db.log_quiz(ss.quiz_label, correct, len(quiz))
    ss.logged = True
pct = 100 * correct / len(quiz)
st.header(f"Score: {correct}/{len(quiz)} ({pct:.0f}%)")
if pct == 100:
    st.balloons()
st.write("MashaAllah — excellent!" if pct >= 80 else "Good effort — review the ones you missed below."
         if pct >= 50 else "Keep practicing; revisit these ayahs in the Memorization tab.")

wrong = [(i, qn) for i, qn in enumerate(quiz) if ss.answers.get(i) != qn.answer]
if wrong:
    st.subheader("Review your mistakes")
    for i, qn in wrong:
        s = q.surah(qn.ayah.surah)
        with st.expander(f"Q{i + 1}: {qn.prompt} — {s.english_name} {qn.ayah.ref}"):
            arabic(qn.ayah.arabic, small=True)
            st.write(qn.ayah.english)
            st.markdown("**Correct answer:**")
            if qn.options_rtl:
                arabic(qn.correct_option, small=True)
            else:
                st.write(qn.correct_option)
            if st.button("☆ Bookmark this ayah", key=f"wbm-{i}"):
                db.add_bookmark(qn.ayah.number, "Missed in a quiz")
                st.toast("Bookmarked")

if st.button("Take another quiz", type="primary"):
    reset()
    st.rerun()
