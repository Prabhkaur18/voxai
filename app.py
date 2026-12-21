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
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&family=Instrument+Serif:ital@0;1&display=swap" rel="stylesheet">
<style>
:root {
    --paper: #F4F5F7;
    --ink: #16181D;
    --muted: #5B6270;
    --line: #DADDE3;
    --rec: #E5484D;
    --done: #1F8A5B;
}

.stApp { background: var(--paper); }
html, body, .stApp, .stMarkdown, button, input, label { font-family: 'Geist', system-ui, sans-serif; color: var(--ink); }
header[data-testid="stHeader"] { background: transparent; }
footer { visibility: hidden; }
.block-container { max-width: 760px; padding-top: 4.5rem; padding-bottom: 4rem; }

/* Header */
.vx-brand { display: flex; align-items: center; gap: 12px; margin-bottom: 0.4rem; }
.vx-dot { width: 12px; height: 12px; border-radius: 50%; background: var(--rec); box-shadow: 0 0 0 5px rgba(229,72,77,0.14); }
.vx-name { font-family: 'Instrument Serif', serif; font-size: 2.6rem; line-height: 1; letter-spacing: -0.01em; }
.vx-lede { color: var(--muted); font-size: 1.05rem; line-height: 1.6; max-width: 34rem; margin: 0.6rem 0 2.2rem; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 1.6rem; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { padding: 0 0 0.7rem; background: none; }
.stTabs [data-baseweb="tab"] p { font-size: 0.95rem; font-weight: 500; color: var(--muted); }
.stTabs [aria-selected="true"] p { color: var(--ink); }
.stTabs [data-baseweb="tab-highlight"] { background: var(--ink); height: 2px; }
.stTabs [data-baseweb="tab-border"] { display: none; }

/* Uploader + recorder */
[data-testid="stFileUploaderDropzone"], [data-testid="stAudioInput"] > div {
    background: #FFFFFF; border: 1px solid var(--line); border-radius: 10px;
}
[data-testid="stFileUploaderDropzone"] button {
    background: var(--ink); color: #fff; border: none; border-radius: 8px; font-weight: 500;
}
[data-testid="stFileUploaderDropzone"] button:hover { background: #2A2D35; color: #fff; }
[data-testid="stWidgetLabel"] p { font-size: 0.9rem; color: var(--muted); }

/* Result steps */
.vx-step { display: grid; grid-template-columns: 2rem 1fr; gap: 0 1rem; padding: 1.3rem 0 0.4rem; border-top: 1px solid var(--line); }
.vx-step:first-of-type { margin-top: 2.4rem; }
.vx-num { font-size: 0.85rem; color: var(--muted); padding-top: 0.15rem; font-variant-numeric: tabular-nums; }
.vx-label { font-size: 0.9rem; font-weight: 500; color: var(--muted); margin-bottom: 0.6rem; }
.vx-quote { font-family: 'Instrument Serif', serif; font-size: 1.9rem; line-height: 1.3; color: var(--ink); }
.vx-quote::before { content: "\201C"; }
.vx-quote::after { content: "\201D"; }
.vx-intents { display: flex; flex-wrap: wrap; gap: 8px; }
.vx-intent { background: #FFFFFF; border: 1px solid var(--line); border-radius: 999px; padding: 4px 12px; font-size: 0.92rem; }
.vx-meta { color: var(--muted); font-size: 0.9rem; margin-top: 0.6rem; }
.vx-result { display: flex; gap: 10px; align-items: baseline; font-size: 1rem; line-height: 1.5; }
.vx-result::before { content: ""; flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--done); transform: translateY(-1px); }
.vx-result.fail::before { background: var(--rec); }
.vx-path { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.85rem; color: var(--muted); margin-top: 0.4rem; }
[data-testid="stCode"] { margin-left: 3rem; }
[data-testid="stCode"] pre { border-radius: 10px; border: 1px solid var(--line); }
.vx-try { margin-top: 2.4rem; color: var(--muted); font-size: 0.92rem; }
.vx-try ul { list-style: none; padding: 0; margin: 0.5rem 0 0; }
.vx-try li { font-family: 'Instrument Serif', serif; font-size: 1.25rem; color: var(--ink); padding: 0.35rem 0; }

@media (max-width: 640px) {
    .block-container { padding-top: 2.5rem; }
    .vx-name { font-size: 2.1rem; }
    .vx-quote { font-size: 1.5rem; }
    .vx-step { grid-template-columns: 1.4rem 1fr; gap: 0 0.7rem; }
    [data-testid="stCode"] { margin-left: 0; }
}
</style>
""")


def step(num: int, label: str, body: str) -> None:
    st.markdown(
        f'<div class="vx-step"><div class="vx-num">{num}</div>'
        f'<div><div class="vx-label">{label}</div>{body}</div></div>',
        unsafe_allow_html=True,
    )


# ---------- Header ----------
st.markdown(
    '<div class="vx-brand"><span class="vx-dot"></span><span class="vx-name">VoxAI</span></div>'
    '<p class="vx-lede">Say what you need. VoxAI writes the code, creates the file, '
    'or summarizes the text, and shows you exactly what it did.</p>',
    unsafe_allow_html=True,
)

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

# ---------- Pipeline ----------
if uploaded_file is None:
    st.markdown(
        '<div class="vx-try">Try saying<ul>'
        '<li>“Write a Python function that checks if a number is prime.”</li>'
        '<li>“Create a file called notes.txt.”</li>'
        '<li>“Summarize this: machine learning lets computers learn from data.”</li>'
        '</ul></div>',
        unsafe_allow_html=True,
    )
else:
    os.makedirs("output", exist_ok=True)
    file_path = os.path.join("output", uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.read())

    with st.spinner("Listening..."):
        text = transcribe_audio(file_path)
    step(1, "What you said", f'<div class="vx-quote">{html.escape(text)}</div>')

    with st.spinner("Working out what you want..."):
        intent = detect_intent(text)
    intents = intent.get("intents") or [intent.get("intent", "general_chat")]
    chips = "".join(
        f'<span class="vx-intent">{INTENT_LABELS.get(i, html.escape(str(i)))}</span>' for i in intents
    )
    details = intent.get("details") or {}
    meta = []
    if details.get("filename"):
        meta.append(f"File: {html.escape(str(details['filename']))}")
    if details.get("language"):
        meta.append(f"Language: {html.escape(str(details['language']))}")
    meta_html = f'<div class="vx-meta">{"&nbsp;&nbsp;".join(meta)}</div>' if meta else ""
    step(2, "What it understood", f'<div class="vx-intents">{chips}</div>{meta_html}')

    with st.spinner("Doing it..."):
        result = execute_action(intent, text)
    ok = result.get("success")
    body = f'<div class="vx-result{"" if ok else " fail"}">{html.escape(str(result.get("message", "")))}</div>'
    if ok and result.get("file_path"):
        body += f'<div class="vx-path">Saved to {html.escape(str(result["file_path"]))}</div>'
    step(3, "What it did", body)

    if result.get("output"):
        st.code(result["output"], language=result.get("language") or "text")
