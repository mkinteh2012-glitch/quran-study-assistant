"""Mushaf-style reader + memorization player, rendered as one self-contained HTML component.

All playback controls (repeat, pause, hide words, font size) run in the browser, so changing
them never interrupts the audio. Only the passage and reciter come from Streamlit.
"""
from __future__ import annotations

import json

from app.quran_data import Ayah, Quran
from app.recitation import arabic_digits

BISMILLAH = "بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ"


def build_data(q: Quran, ayahs: list[Ayah], audio: dict[int, str], fallback, bism_audio: str | None) -> dict:
    surahs = {}
    for a in ayahs:
        s = q.surah(a.surah)
        surahs[a.surah] = {"name": s.name, "en": s.english_name, "meaning": s.english_meaning,
                           "count": s.ayah_count, "type": s.revelation_type}
    return {
        "items": [{
            "n": a.number, "s": a.surah, "a": a.number_in_surah, "ar": a.arabic, "en": a.english,
            "num": arabic_digits(a.number_in_surah), "au": audio.get(a.number) or fallback(a.number),
        } for a in ayahs],
        "surahs": surahs,
        "bism": bism_audio,
        "bismText": BISMILLAH,
    }


def render_html(data: dict) -> str:
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", payload)


TEMPLATE = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Amiri+Quran&family=Amiri:wght@400;700&display=swap" rel="stylesheet">
<style>
  :root { --green:#1f7a5a; --gold:#c9a227; --paper:#fffdf6; --line:#e6e1d3; --fs:32px; }
  * { box-sizing: border-box; }
  html, body { margin:0; height:100%; font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
               color:#222; background:transparent; }
  #app { display:flex; flex-direction:column; height:100vh; border:1px solid var(--line);
         border-radius:12px; overflow:hidden; background:var(--paper); }
  #bar { padding:8px 10px; border-bottom:1px solid var(--line); background:#f6f3ea;
         display:flex; flex-wrap:wrap; gap:6px 14px; align-items:center; font-size:13px; }
  #bar .grp { display:flex; align-items:center; gap:5px; }
  #bar label { color:#555; }
  button, select { font:inherit; font-size:13px; border:1px solid #cfc9b8; background:#fff;
                   border-radius:7px; padding:4px 8px; cursor:pointer; }
  button:hover { border-color:var(--green); }
  button.primary { background:var(--green); color:#fff; border-color:var(--green); min-width:78px; }
  #status { flex-basis:100%; font-size:12.5px; color:#555; min-height:16px; }
  #status b { color:var(--green); }
  #main { flex:1; display:grid; grid-template-columns: minmax(0,2fr) minmax(0,3fr); min-height:0; }
  #main.notr { grid-template-columns: minmax(0,1fr); }
  #main.notr #trcol { display:none; }
  #trcol, #arcol { overflow-y:auto; padding:14px 18px 40px; }
  #trcol { border-right:1px solid var(--line); line-height:1.75; font-size:15.5px; }
  #arcol { direction:rtl; text-align:justify; text-align-last:center; font-family:'Amiri Quran','Amiri',serif;
           font-size:var(--fs); line-height:2.15; }
  .banner { direction:rtl; text-align:center; margin:6px auto 4px; padding:4px 12px; max-width:420px;
            border:2px solid var(--gold); border-radius:30px; color:var(--green);
            font-family:'Amiri',serif; font-size:22px; line-height:1.5; background:#fbf7e8; }
  .banner small { display:block; direction:ltr; font-family:system-ui,sans-serif; font-size:11.5px; color:#777; }
  .bism { text-align:center; text-align-last:center; color:#333; margin-bottom:2px; }
  .trhead { font-weight:600; color:var(--green); margin:10px 0 4px; font-size:14px; }
  .ayah { border-radius:10px; padding:0 2px; transition:background .2s; }
  .ayah.cur, .tr.cur { background:#fff0b8; box-shadow:0 0 0 2px #fff0b8; }
  .ayah.inrange, .tr.inrange { background:#eef6f1; }
  .ayah.cur.inrange, .tr.cur.inrange { background:#fff0b8; }
  .mk { display:inline-flex; align-items:center; justify-content:center; min-width:1.5em; height:1.5em;
        padding:0 .2em; margin:0 .2em; border:2px solid var(--green); border-radius:50%;
        box-shadow:0 0 0 2px var(--paper), 0 0 0 3.5px var(--gold); color:var(--green);
        font-family:'Amiri',serif; font-size:.55em; line-height:1; vertical-align:middle; cursor:pointer;
        user-select:none; }
  .mk:hover { background:var(--green); color:#fff; }
  .w { border-radius:6px; }
  .w.h { color:transparent; background:#e4ece6; cursor:pointer; }
  .w.rv { color:#b0451f; }
  .tr { cursor:pointer; border-radius:6px; }
  .tr .n { color:var(--green); font-weight:600; font-size:.85em; }
  #gear { display:none; }
  #opts { display:contents; }
  @media (max-width: 640px) {
    :root { --fs:27px; }
    #bar { gap:6px; padding:8px; }
    #bar button { min-height:42px; min-width:42px; font-size:15px; }
    #bar select { min-height:40px; font-size:16px; min-width:0; }
    #bar .transport { width:100%; }
    #bar .transport .primary { flex:1; }
    #gear { display:inline-block; }
    #opts { display:none; width:100%; max-height:46vh; overflow-y:auto; gap:8px; }
    #opts.open { display:grid; grid-template-columns:1fr 1fr; }
    #opts .grp { flex-wrap:wrap; }
    #opts .grp > label { width:100%; }
    #opts .grp > select { flex:1; }
    #opts .wide { grid-column:1 / -1; }
    #opts .wide > label { width:auto; }
    #opts input[type=checkbox] { width:20px; height:20px; vertical-align:middle; }
    /* Arabic on top, translation in its own scrolling pane underneath */
    #main { grid-template-columns:minmax(0,1fr); grid-template-rows:minmax(0,3fr) minmax(0,2fr); }
    #main.notr { grid-template-rows:minmax(0,1fr); }
    #trcol { order:2; border-right:none; border-top:2px solid var(--line); padding:8px 12px 24px; }
    #arcol { padding:8px 10px 32px; }
    .banner { font-size:19px; }
    .mk { min-width:1.7em; height:1.7em; }
  }
</style></head>
<body><div id="app">
  <div id="bar">
    <div class="grp transport">
      <button id="play" class="primary">▶ Play</button>
      <button id="stop" title="Stop">⏹</button>
      <button id="prev" title="Previous ayah">⏮</button>
      <button id="next" title="Next ayah">⏭</button>
      <button id="gear" aria-expanded="false" aria-controls="opts" title="Repeat, pause, speed and memorize settings">⚙</button>
    </div>
    <div id="opts">
    <div class="grp wide"><label>From</label><select id="from"></select><label>to</label><select id="to"></select></div>
    <div class="grp"><label>Repeat ayah</label>
      <select id="vrep"><option>1</option><option>2</option><option selected>3</option><option>5</option>
        <option>7</option><option>10</option><option>20</option><option value="inf">∞</option></select></div>
    <div class="grp"><label>Repeat range</label>
      <select id="rrep"><option selected>1</option><option>2</option><option>3</option><option>5</option>
        <option>10</option><option value="inf">∞</option></select></div>
    <div class="grp"><label>Pause after ayah</label>
      <select id="pause"><option value="0" selected>None</option><option value="1">1 s</option>
        <option value="2">2 s</option><option value="3">3 s</option><option value="5">5 s</option>
        <option value="x1">Ayah length (recite back)</option><option value="x2">2× ayah length</option></select></div>
    <div class="grp"><label>Speed</label>
      <select id="speed"><option value="0.75">0.75×</option><option value="1" selected>1×</option>
        <option value="1.25">1.25×</option><option value="1.5">1.5×</option></select></div>
    <div class="grp wide"><label>Memorize</label>
      <select id="mode"><option value="full">Show all words</option><option value="first">First word only</option>
        <option value="half">Hide 2nd half</option><option value="alt">Hide every other word</option>
        <option value="all">Hide all words</option></select>
      <button id="reveal" title="Reveal or re-hide all hidden words">Reveal all</button></div>
    <div class="grp wide">
      <button id="smaller" title="Smaller Arabic">A−</button><button id="bigger" title="Larger Arabic">A+</button>
      <label><input type="checkbox" id="trtoggle" checked> Translation</label>
      <label><input type="checkbox" id="bismtoggle" checked> Bismillah audio</label>
    </div>
    </div>
    <div id="status">Tap an ayah number (or its translation) to play from there. Hidden words: tap to reveal.</div>
  </div>
  <div id="main"><div id="trcol"></div><div id="arcol"></div></div>
  <audio id="audio" preload="auto"></audio>
</div>
<script>
const D = __DATA__;
const items = D.items;
const $ = (id) => document.getElementById(id);
const audio = $("audio"), ar = $("arcol"), tr = $("trcol");
const S = { i: -1, vRep: 0, rRep: 0, inBism: false, bismDone: false, playing: false, timer: null, revealed: false };

// ---------- render ----------
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
let block = null;
items.forEach((it, i) => {
  if (it.a === 1 || i === 0) {
    const s = D.surahs[it.s];
    if (it.a === 1) {
      const b = el("div", "banner", "سُورَةُ " + s.name.replace(/^سُورَةُ\s*/, ""));
      b.appendChild(el("small", null, `${it.s}. ${s.en} · ${s.meaning} · ${s.count} ayahs · ${s.type}`));
      ar.appendChild(b);
      if (it.s !== 1 && it.s !== 9) ar.appendChild(el("div", "bism", D.bismText));
      tr.appendChild(el("div", "trhead", `${it.s}. ${s.en} — ${s.meaning}`));
    } else if (i === 0) {
      tr.appendChild(el("div", "trhead", `${it.s}. ${s.en} (from ayah ${it.a})`));
    }
    block = el("div", "block"); ar.appendChild(block);
  }
  const sp = el("span", "ayah"); sp.dataset.i = i;
  it.ar.split(/\s+/).forEach((w) => { const ws = el("span", "w", w); sp.appendChild(ws); sp.appendChild(document.createTextNode(" ")); });
  const mk = el("span", "mk", it.num); mk.title = `${it.s}:${it.a} — play from here`; mk.dataset.i = i;
  sp.appendChild(mk); block.appendChild(sp); block.appendChild(document.createTextNode(" "));
  const t = el("span", "tr"); t.dataset.i = i;
  t.appendChild(el("span", "n", `(${it.a}) `)); t.appendChild(document.createTextNode(it.en + " "));
  tr.appendChild(t);
  [$("from"), $("to")].forEach((sel) => { const o = el("option", null, `${it.s}:${it.a}`); o.value = i; sel.appendChild(o); });
});
$("to").value = items.length - 1;
const ayahEls = [...document.querySelectorAll(".ayah")], trEls = [...document.querySelectorAll(".tr")];

// ---------- helpers ----------
const num = (v) => (v === "inf" ? Infinity : Number(v));
const from = () => Number($("from").value), to = () => Number($("to").value);
function markRange() {
  const a = from(), b = to();
  ayahEls.forEach((e, k) => e.classList.toggle("inrange", k >= a && k <= b && !(a === 0 && b === items.length - 1)));
  trEls.forEach((e, k) => e.classList.toggle("inrange", k >= a && k <= b && !(a === 0 && b === items.length - 1)));
}
// Scrolls only the pane; scrollIntoView would also drag the whole Streamlit page around.
function scrollPane(pane, e) {
  const p = pane.getBoundingClientRect(), r = e.getBoundingClientRect();
  const lead = Math.max(12, (p.height - r.height) / 2);
  pane.scrollTo({ top: pane.scrollTop + r.top - p.top - lead, behavior: "smooth" });
}
function highlight(i) {
  ayahEls.forEach((e) => e.classList.remove("cur")); trEls.forEach((e) => e.classList.remove("cur"));
  if (i < 0) return;
  ayahEls[i].classList.add("cur"); trEls[i].classList.add("cur");
  scrollPane(ar, ayahEls[i]);
  if (!$("main").classList.contains("notr")) scrollPane(tr, trEls[i]);
}
function status(msg) { $("status").innerHTML = msg; }
function describe() {
  const it = items[S.i]; if (!it) return;
  const vr = $("vrep").value === "inf" ? "∞" : $("vrep").value, rr = $("rrep").value === "inf" ? "∞" : $("rrep").value;
  status(`${S.inBism ? "Bismillah before " : "Playing "}<b>${it.s}:${it.a}</b> · ayah repeat ${S.vRep + 1}/${vr} · range pass ${S.rRep + 1}/${rr}`);
}
function setPlayBtn() { $("play").textContent = S.playing ? "⏸ Pause" : "▶ Play"; }

// ---------- playback ----------
function playSrc(src) {
  audio.src = src; audio.playbackRate = Number($("speed").value);
  audio.play().then(() => { S.playing = true; setPlayBtn(); describe(); })
    .catch(() => { S.playing = false; setPlayBtn(); status("Press ▶ Play to start audio (the browser blocked autoplay)."); });
}
function playCurrent() {
  clearTimeout(S.timer);
  const it = items[S.i]; highlight(S.i);
  if ($("bismtoggle").checked && D.bism && it.a === 1 && it.s !== 1 && it.s !== 9 && S.vRep === 0 && !S.bismDone) {
    S.inBism = true; playSrc(D.bism); return;
  }
  S.inBism = false; playSrc(it.au);
}
function goTo(i) { S.i = i; S.vRep = 0; S.bismDone = false; playCurrent(); }
function stop(msg) {
  clearTimeout(S.timer); audio.pause(); S.playing = false; S.inBism = false; setPlayBtn();
  status(msg || "Stopped.");
}
function pauseMs() {
  const v = $("pause").value;
  if (v === "x1" || v === "x2") return (isFinite(audio.duration) ? audio.duration : 5) * 1000 * (v === "x2" ? 2 : 1) / Number($("speed").value);
  return Number(v) * 1000;
}
function afterAyah() {
  S.vRep++;
  if (S.vRep < num($("vrep").value)) return playCurrent();
  S.vRep = 0;
  const nx = S.i + 1;
  if (nx > to() || nx >= items.length) {
    S.rRep++;
    if (S.rRep < num($("rrep").value)) return goTo(from());
    S.rRep = 0; S.i = -1; highlight(-1);
    return stop("✅ Finished. Press ▶ Play to go again.");
  }
  goTo(nx);
}
audio.addEventListener("ended", () => {
  if (S.inBism) { S.inBism = false; S.bismDone = true; return playCurrent(); }
  const wait = pauseMs();
  if (wait > 0) {
    const it = items[S.i];
    status(`🗣️ Your turn — recite <b>${it.s}:${it.a}</b> (${Math.round(wait / 1000)} s)…`);
    S.timer = setTimeout(afterAyah, wait);
  } else afterAyah();
});
audio.addEventListener("error", () => {
  if (!audio.src) return;
  status("⚠️ Audio unavailable for this ayah — skipping.");
  S.timer = setTimeout(() => { if (S.inBism) { S.inBism = false; S.bismDone = true; playCurrent(); } else { S.vRep = Infinity; afterAyah(); } }, 1200);
});

$("play").onclick = () => {
  $("opts").classList.remove("open"); $("gear").setAttribute("aria-expanded", "false");  // phones only
  if (S.playing) { clearTimeout(S.timer); audio.pause(); S.playing = false; setPlayBtn(); status("Paused."); return; }
  if (S.i >= 0 && audio.src && !audio.ended && audio.currentTime > 0) {
    audio.play(); S.playing = true; setPlayBtn(); describe(); return;
  }
  S.rRep = 0; goTo(S.i >= 0 ? S.i : from());
};
$("stop").onclick = () => { S.i = -1; S.rRep = 0; highlight(-1); stop(); audio.currentTime = 0; };
$("prev").onclick = () => goTo(Math.max(0, (S.i < 0 ? from() : S.i) - 1));
$("next").onclick = () => goTo(Math.min(items.length - 1, (S.i < 0 ? from() : S.i) + 1));
$("speed").onchange = () => { audio.playbackRate = Number($("speed").value); };
$("from").onchange = () => { if (to() < from()) $("to").value = $("from").value; markRange(); };
$("to").onchange = () => { if (to() < from()) $("from").value = $("to").value; markRange(); };

function playFrom(i) {
  if (i < from() || i > to()) { $("from").value = i; if (to() < i) $("to").value = items.length - 1; markRange(); }
  S.rRep = 0; goTo(i);
}
ar.addEventListener("click", (e) => {
  const t = e.target;
  if (t.classList.contains("mk")) return playFrom(Number(t.dataset.i));
  if (t.classList.contains("w") && t.classList.contains("h")) { t.classList.remove("h"); t.classList.add("rv"); }
});
tr.addEventListener("click", (e) => { const t = e.target.closest(".tr"); if (t) playFrom(Number(t.dataset.i)); });

// ---------- memorization ----------
function applyMode() {
  const m = $("mode").value; S.revealed = false; $("reveal").textContent = "Reveal all";
  ayahEls.forEach((a) => {
    const ws = [...a.querySelectorAll(".w")];
    ws.forEach((w, k) => {
      const hide = m === "all" || (m === "first" && k > 0) || (m === "alt" && k % 2 === 1) ||
                   (m === "half" && k >= Math.ceil(ws.length / 2));
      w.classList.toggle("h", hide); w.classList.remove("rv");
    });
  });
}
$("mode").onchange = applyMode;
$("reveal").onclick = () => {
  if (S.revealed) return applyMode();
  document.querySelectorAll(".w.h").forEach((w) => { w.classList.remove("h"); w.classList.add("rv"); });
  S.revealed = true; $("reveal").textContent = "Hide again";
};
const phone = matchMedia("(max-width: 640px)").matches;
let fs = phone ? 27 : 32;
$("bigger").onclick = () => { fs = Math.min(60, fs + 4); document.documentElement.style.setProperty("--fs", fs + "px"); };
$("smaller").onclick = () => { fs = Math.max(18, fs - 4); document.documentElement.style.setProperty("--fs", fs + "px"); };
const syncTr = () => $("main").classList.toggle("notr", !$("trtoggle").checked);
$("trtoggle").onchange = syncTr;
$("gear").onclick = () => $("gear").setAttribute("aria-expanded", $("opts").classList.toggle("open"));
if (phone) {
  $("trtoggle").checked = false; syncTr();  // small screen: Arabic only until asked for
  status("Tap an ayah number to play from there. ⚙ has repeat, pause, memorize and translation.");
  // Fit the player to the phone's screen instead of the fixed desktop height.
  try { const f = window.frameElement, h = window.parent.innerHeight;
        if (f && h) f.style.height = Math.max(420, Math.min(720, h - 90)) + "px"; } catch (e) {}
}
</script></body></html>
"""
