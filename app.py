import html
import os

import streamlit as st
from dotenv import load_dotenv

from stt import transcribe_audio
from intent import detect_intent
from tools import execute_action

load_dotenv()

st.set_page_config(page_title="VoxAI", page_icon=":material/graphic_eq:", layout="centered")

INTENT_LABELS = {
    "write_code": "Write code",
    "create_file": "Create a file",
    "summarize": "Summarize",
    "general_chat": "Answer a question",
}

st.html(r"""
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@400;500;600&family=Instrument+Serif:ital@0;1&display=swap" rel="stylesheet">
<style>
:root {
    --paper: #F3EEE6;
    --ink: #141414;
    --muted: #6B665E;
    --blue: #1F3BFF;
    --yellow: #FFD23F;
}
.stApp { background: var(--paper); }
html, body, .stApp, .stMarkdown, button, input, label, p { font-family: 'Archivo', system-ui, sans-serif; color: var(--ink); }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
.block-container { max-width: 980px; padding-top: 2.2rem; padding-bottom: 5rem; }

.vx-bar { display: flex; justify-content: space-between; align-items: baseline; padding-bottom: 0.9rem; border-bottom: 2px solid var(--ink); font-size: 0.95rem; }
.vx-bar b { font-weight: 600; font-size: 1.15rem; letter-spacing: -0.01em; }
.vx-hero { font-family: 'Instrument Serif', serif; font-size: clamp(3rem, 8vw, 6.2rem); line-height: 0.95; letter-spacing: -0.02em; margin: 2.6rem 0 1.2rem; }
.vx-hero em { font-style: italic; }
.vx-sub { font-size: 1.1rem; line-height: 1.55; color: var(--muted); max-width: 36rem; margin-bottom: 2.4rem; }

.stTabs { margin-top: 1.6rem; }
.stTabs [role="tablist"] { gap: 0 !important; border: 2px solid var(--ink) !important; width: fit-content; }
.stTabs [role="tab"] { padding: 0.55rem 1.3rem !important; margin: 0 !important; background: transparent; border-radius: 0; height: auto; }
.stTabs [role="tab"] p { font-size: 0.95rem; font-weight: 500; }
.stTabs [role="tab"][aria-selected="true"] { background: var(--ink) !important; }
.stTabs [role="tab"][aria-selected="true"] p { color: var(--paper) !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"], .stTabs .react-aria-SelectionIndicator { display: none !important; }
.stTabs [role="tab"] { cursor: pointer; }
[data-testid="stFileUploaderDropzone"], [data-testid="stAudioInput"] > div { background: #FBF8F3; border: 2px solid var(--ink); border-radius: 0; }
[data-testid="stFileUploaderDropzone"] button { background: var(--blue); color: #fff; border: none; border-radius: 0; font-weight: 500; }
[data-testid="stFileUploaderDropzone"] button:hover { background: var(--ink); color: #fff; }
[data-testid="stWidgetLabel"] p { font-size: 0.95rem; color: var(--muted); }

.vx-try { margin-top: 3.2rem; border-top: 2px solid var(--ink); }
.vx-try-head { font-size: 0.95rem; color: var(--muted); padding: 0.9rem 0 0.2rem; }
.vx-try-line { font-family: 'Instrument Serif', serif; font-size: clamp(1.5rem, 3.2vw, 2.2rem); line-height: 1.2; padding: 0.7rem 0; border-bottom: 1px solid rgba(20,20,20,0.18); }

.vx-said { font-family: 'Instrument Serif', serif; font-size: clamp(2.2rem, 5.5vw, 4.2rem); line-height: 1.02; letter-spacing: -0.015em; margin: 3rem 0 1.8rem; }
.vx-blocks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); }
.vx-block { padding: 1.1rem 1.2rem 1.3rem; min-height: 8.5rem; display: flex; flex-direction: column; justify-content: space-between; }
.vx-block span { font-size: 0.95rem; }
.vx-block strong { font-family: 'Instrument Serif', serif; font-weight: 400; font-size: clamp(1.6rem, 3vw, 2.3rem); line-height: 1.05; margin-top: 1.2rem; word-break: break-word; }
.vx-b1 { background: var(--blue); } .vx-b1 * { color: #fff; }
.vx-b2 { background: var(--yellow); }
.vx-b3 { background: var(--ink); } .vx-b3 * { color: var(--paper); }
.vx-b3.fail { background: #C8341F; }
.vx-msg { font-size: 1.05rem; line-height: 1.55; margin: 1.6rem 0 1rem; max-width: 44rem; }
.vx-text { background: #FBF8F3; border: 2px solid var(--ink); padding: 1.2rem 1.4rem; font-size: 1.05rem; line-height: 1.65; white-space: pre-wrap; }
[data-testid="stCode"] pre { border-radius: 0; border: 2px solid var(--ink); background: #FBF8F3; }

@media (max-width: 700px) {
    .vx-blocks { grid-template-columns: 1fr; }
    .vx-block { min-height: 0; }
    .vx-block strong { margin-top: 0.5rem; }
}
</style>
""")

# ---------- Header ----------
st.markdown(
    '<div class="vx-bar"><b>VoxAI</b><span>Speak. It acts.</span></div>',
    unsafe_allow_html=True,
)

hero = st.empty()

# ---------- Input ----------
tab_rec, tab_up = st.tabs(["Record", "Upload a file"])
uploaded_file = None

with tab_rec:
    mic_file = st.audio_input("Press the mic and speak your request")
    if mic_file:
        uploaded_file = mic_file

with tab_up:
    file = st.file_uploader("WAV, MP3 or MP4", type=["wav", "mp3", "mp4"])
    if file:
        uploaded_file = file

# ---------- Empty state ----------
if uploaded_file is None:
    hero.markdown(
        '<div class="vx-hero">Say it.<br><em>VoxAI</em> does it.</div>'
        '<div class="vx-sub">Speak a request. VoxAI writes the code, creates the file, '
        'or summarizes the text, and shows you exactly what it did.</div>',
        unsafe_allow_html=True,
    )
    examples = [
        "Write a Python function that checks if a number is prime.",
        "Create a file called notes.txt.",
        "Summarize this: machine learning lets computers learn from data.",
    ]
    st.markdown(
        '<div class="vx-try"><div class="vx-try-head">Try saying</div>'
        + "".join(f'<div class="vx-try-line">“{e}”</div>' for e in examples)
        + "</div>",
        unsafe_allow_html=True,
    )

# ---------- Pipeline ----------
else:
    os.makedirs("output", exist_ok=True)
    file_path = os.path.join("output", uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.read())

    with st.spinner("Listening..."):
        text = transcribe_audio(file_path)
    st.markdown(f'<div class="vx-said">“{html.escape(text)}”</div>', unsafe_allow_html=True)

    with st.spinner("Working out what you want..."):
        intent = detect_intent(text)
    intents = intent.get("intents") or [intent.get("intent", "general_chat")]
    understood = " + ".join(INTENT_LABELS.get(i, str(i)) for i in intents)

    with st.spinner("Doing it..."):
        result = execute_action(intent, text)
    ok = bool(result.get("success"))
    saved = result.get("file_path")
    if not ok:
        done = "Didn't work"
    elif saved:
        done = ", ".join(os.path.basename(p.strip()) for p in str(saved).split(","))
    else:
        done = "Answered"

    words = len(text.split())
    st.markdown(
        '<div class="vx-blocks">'
        f'<div class="vx-block vx-b1"><span>Heard</span><strong>{words} word{"s" if words != 1 else ""}</strong></div>'
        f'<div class="vx-block vx-b2"><span>Understood</span><strong>{html.escape(understood)}</strong></div>'
        f'<div class="vx-block vx-b3{"" if ok else " fail"}"><span>{"Done" if ok else "Failed"}</span><strong>{html.escape(done)}</strong></div>'
        "</div>"
        f'<div class="vx-msg">{html.escape(str(result.get("message", "")))}</div>',
        unsafe_allow_html=True,
    )

    output = result.get("output")
    if output:
        lang = (result.get("language") or "text").lower()
        if lang in ("text", "markdown", "plain"):
            st.markdown(f'<div class="vx-text">{html.escape(str(output))}</div>', unsafe_allow_html=True)
        else:
            st.code(output, language=lang)
