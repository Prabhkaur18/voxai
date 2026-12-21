import hashlib
import html
import io
import os
import re
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from stt import transcribe_audio
from intent import detect_intent
from tools import execute_action

load_dotenv()

LOGO_SVG = (
    '<svg class="vx-logo" viewBox="0 0 90 90" aria-hidden="true">'
    '<rect width="90" height="90" fill="#FFD23F"/>'
    '<rect x="15" y="18" width="7" height="14" fill="#141414"/><rect x="26" y="24" width="7" height="22" fill="#141414"/>'
    '<rect x="37" y="32" width="7" height="34" fill="#1F3BFF"/><rect x="48" y="32" width="7" height="34" fill="#1F3BFF"/>'
    '<rect x="59" y="24" width="7" height="22" fill="#141414"/><rect x="70" y="18" width="7" height="14" fill="#141414"/>'
    "</svg>"
)

st.set_page_config(page_title="VoxAI", page_icon=str(Path(__file__).parent / "assets" / "logo.png"), layout="centered")

INTENT_LABELS = {
    "write_code": "Write code",
    "create_file": "Create a file",
    "summarize": "Summarize",
    "general_chat": "Answer a question",
    "edit_last": "Change the last file",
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

.vx-bar { display: flex; justify-content: space-between; align-items: center; padding-bottom: 0.9rem; border-bottom: 2px solid var(--ink); font-size: 0.95rem; }
.vx-brand { display: flex; align-items: center; gap: 10px; }
.vx-logo { width: 28px; height: 28px; display: block; }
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

.stForm { border: none !important; padding: 0 !important; }
[data-testid="stTextArea"] textarea { background: #FBF8F3; border: 2px solid var(--ink); border-radius: 0; font-size: 1.05rem; }
.stFormSubmitButton button, .stDownloadButton button, .stButton button {
    border-radius: 0; border: 2px solid var(--ink); background: transparent; color: var(--ink); font-weight: 500;
}
.stFormSubmitButton button { background: var(--blue); border-color: var(--blue); color: #fff; }
.stFormSubmitButton button:hover { background: var(--ink); border-color: var(--ink); color: #fff; }
.stDownloadButton button { background: var(--ink); color: var(--paper); }
.stDownloadButton button:hover { background: var(--blue); border-color: var(--blue); color: #fff; }
.stFormSubmitButton button p, .stDownloadButton button p { color: #fff !important; }
.stDownloadButton button p { color: var(--paper) !important; }
.stDownloadButton button:hover p { color: #fff !important; }
[data-testid="stExpander"] details { border-radius: 0; border: 1px solid rgba(20,20,20,0.25); background: transparent; }
.st-key-vxtext [data-testid="stCode"] pre, .st-key-vxtext [data-testid="stCode"] code {
    font-family: 'Archivo', system-ui, sans-serif !important; font-size: 1.05rem !important; line-height: 1.65 !important; color: var(--ink) !important;
}
.st-key-vxtext [data-testid="stCode"] pre { padding: 1.2rem 3rem 1.2rem 1.4rem !important; }
.st-key-vxnote { background: var(--yellow); padding: 1.1rem 1.3rem 0.6rem; }
.st-key-vxnote p, .st-key-vxnote li { font-size: 0.98rem; line-height: 1.55; color: var(--ink); }
.st-key-vxnote code { background: rgba(20,20,20,0.1); color: var(--ink); }
.vx-note-head { font-family: 'Instrument Serif', serif; font-size: 1.6rem; line-height: 1.1; margin-bottom: 0.4rem; }
[data-testid="stToggle"] p { color: var(--muted); font-size: 0.92rem; }
.vx-earlier-head { margin-top: 4rem; padding-top: 0.9rem; border-top: 2px solid var(--ink); font-size: 0.95rem; color: var(--muted); }
.vx-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 1rem; align-items: baseline; padding: 1rem 0 0.4rem; border-bottom: 1px solid rgba(20,20,20,0.18); }
.vx-row-said { font-family: 'Instrument Serif', serif; font-size: 1.45rem; line-height: 1.2; }
.vx-row-meta { font-size: 0.9rem; color: var(--muted); white-space: nowrap; }
[data-testid="stAudio"] { display: none; }
</style>
""")

# ---------- Session state ----------
ss = st.session_state
ss.setdefault("history", [])
ss.setdefault("seen", set())
ss.setdefault("speak_id", None)
ss.setdefault("session_dir", str(Path("output") / uuid.uuid4().hex[:12]))


def strip_markdown(text: str) -> str:
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"[*_`#>|]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


@st.cache_data(show_spinner=False, max_entries=64)
def speech_mp3(text: str) -> bytes:
    from gtts import gTTS
    buf = io.BytesIO()
    gTTS(text=text, lang="en").write_to_fp(buf)
    return buf.getvalue()


def run_request(text: str) -> None:
    """Understand the request, act on it and add the result to the history."""
    last = next((h for h in reversed(ss.history) if h.get("filename") and h.get("output")), None)
    recent = "\n".join(f"User: {h['text']}\nVoxAI: {h['spoken']}" for h in ss.history[-3:])
    with st.spinner("Working out what you want..."):
        intent = detect_intent(text, previous_file=last["filename"] if last else None)
    context = {"history": recent}
    if last:
        context.update(filename=last["filename"], language=last.get("language"), output=last["output"])
    with st.spinner("Doing it..."):
        result = execute_action(intent, text, context=context, out_dir=ss.session_dir)

    intents = intent.get("intents") or [intent.get("intent", "general_chat")]
    if "write_code" in intents and "create_file" in intents:
        intents = [i for i in intents if i != "create_file"]
    if "edit_last" in intents and not last:
        intents = [i for i in intents if i != "edit_last"] or ["general_chat"]

    files = []
    for path in str(result.get("file_path") or "").split(","):
        path = path.strip()
        if path and os.path.isfile(path):
            files.append((os.path.basename(path), Path(path).read_bytes()))

    ok = bool(result.get("success"))
    output = result.get("output")
    is_chat = intents == ["general_chat"]
    spoken = strip_markdown(str(output))[:600] if (ok and is_chat and output) else str(result.get("message", ""))

    item = {
        "id": uuid.uuid4().hex,
        "text": text,
        "understood": " + ".join(INTENT_LABELS.get(i, str(i)) for i in intents),
        "ok": ok,
        "message": str(result.get("message", "")),
        "output": output,
        "language": (result.get("language") or "text").lower(),
        "explanation": str(result.get("explanation") or "").strip(),
        "is_edit": "edit_last" in intents,
        "files": files,
        "filename": files[0][0] if files else None,
        "spoken": spoken,
    }
    ss.history.append(item)
    ss.speak_id = item["id"]


def is_new(data: bytes) -> bool:
    key = hashlib.sha1(data).hexdigest()
    if key in ss.seen:
        return False
    ss.seen.add(key)
    return True


# ---------- Header ----------
st.markdown(
    f'<div class="vx-bar"><b class="vx-brand">{LOGO_SVG}VoxAI</b><span>Speak. It acts.</span></div>',
    unsafe_allow_html=True,
)
hero = st.empty()

# ---------- Input ----------
tab_rec, tab_type, tab_up = st.tabs(["Record", "Type", "Upload a file"])
new_audio = None
typed = None

with tab_rec:
    mic = st.audio_input("Press the mic and speak your request")
    if mic is not None:
        data = mic.getvalue()
        if is_new(data):
            new_audio = ("recording.wav", data)

with tab_type:
    with st.form("type_form", clear_on_submit=True, border=False):
        typed_text = st.text_area(
            "Type your request", placeholder="Write a Python function that reverses a string",
            height=110, label_visibility="collapsed",
        )
        if st.form_submit_button("Run request") and typed_text.strip():
            typed = typed_text.strip()

with tab_up:
    up = st.file_uploader("WAV, MP3 or MP4", type=["wav", "mp3", "mp4"])
    if up is not None:
        data = up.getvalue()
        if is_new(data):
            new_audio = (up.name, data)

speak = st.toggle("Speak replies out loud", value=True)

# ---------- Run a new request ----------
if new_audio:
    os.makedirs(ss.session_dir, exist_ok=True)
    audio_path = os.path.join(ss.session_dir, os.path.basename(new_audio[0]))
    with open(audio_path, "wb") as f:
        f.write(new_audio[1])
    with st.spinner("Listening..."):
        heard = transcribe_audio(audio_path)
    if heard.startswith("["):
        st.error(heard.strip("[]"))
    else:
        run_request(heard)
elif typed:
    run_request(typed)

# ---------- Empty state ----------
if not ss.history:
    hero.markdown(
        '<div class="vx-hero">Say it.<br><em>VoxAI</em> does it.</div>'
        '<div class="vx-sub">Speak or type a request. VoxAI writes the code, creates the file, '
        'or summarizes the text, and shows you exactly what it did. Then ask for changes '
        'like “now add comments”.</div>',
        unsafe_allow_html=True,
    )
    examples = [
        "Write a Python function that checks if a number is prime.",
        "Now add comments to it.",
        "Summarize this: machine learning lets computers learn from data.",
    ]
    st.markdown(
        '<div class="vx-try"><div class="vx-try-head">Try saying</div>'
        + "".join(f'<div class="vx-try-line">“{e}”</div>' for e in examples)
        + "</div>",
        unsafe_allow_html=True,
    )

# ---------- Latest result ----------
else:
    cur = ss.history[-1]
    st.markdown(f'<div class="vx-said">“{html.escape(cur["text"])}”</div>', unsafe_allow_html=True)

    words = len(cur["text"].split())
    if not cur["ok"]:
        done = "Didn't work"
    elif cur["files"]:
        done = ", ".join(name for name, _ in cur["files"])
    else:
        done = "Answered"
    st.markdown(
        '<div class="vx-blocks">'
        f'<div class="vx-block vx-b1"><span>Heard</span><strong>{words} word{"s" if words != 1 else ""}</strong></div>'
        f'<div class="vx-block vx-b2"><span>Understood</span><strong>{html.escape(cur["understood"])}</strong></div>'
        f'<div class="vx-block vx-b3{"" if cur["ok"] else " fail"}"><span>{"Done" if cur["ok"] else "Failed"}</span><strong>{html.escape(done)}</strong></div>'
        "</div>"
        f'<div class="vx-msg">{html.escape(cur["message"])}</div>',
        unsafe_allow_html=True,
    )

    if speak and ss.speak_id == cur["id"] and cur["spoken"]:
        try:
            st.audio(speech_mp3(cur["spoken"]), format="audio/mp3", autoplay=True)
        except Exception as e:
            print("TTS error:", repr(e))
    ss.speak_id = None

    for name, data in cur["files"]:
        st.download_button(f"Download {name}", data=data, file_name=name, key=f"dl-{cur['id']}-{name}")

    if cur["output"]:
        if cur["language"] in ("text", "markdown", "plain"):
            with st.container(key="vxtext"):
                st.code(str(cur["output"]), language=None, wrap_lines=True)
        elif cur.get("explanation"):
            col_code, col_note = st.columns([3, 2], gap="medium")
            with col_code:
                st.code(cur["output"], language=cur["language"])
            with col_note:
                with st.container(key="vxnote"):
                    st.markdown(f'<div class="vx-note-head">{"What changed" if cur.get("is_edit") else "How it works"}</div>', unsafe_allow_html=True)
                    st.markdown(cur["explanation"])
        else:
            st.code(cur["output"], language=cur["language"])

    # ---------- History ----------
    earlier = ss.history[:-1]
    if earlier:
        st.markdown(f'<div class="vx-earlier-head">Earlier in this session ({len(earlier)})</div>', unsafe_allow_html=True)
        for item in reversed(earlier):
            meta = item["understood"] if item["ok"] else "Failed"
            st.markdown(
                f'<div class="vx-row"><div class="vx-row-said">“{html.escape(item["text"])}”</div>'
                f'<div class="vx-row-meta">{html.escape(meta)}</div></div>',
                unsafe_allow_html=True,
            )
            with st.expander("Show result"):
                st.markdown(html.escape(item["message"]))
                for name, data in item["files"]:
                    st.download_button(f"Download {name}", data=data, file_name=name, key=f"dl-{item['id']}-{name}")
                if item.get("explanation"):
                    st.markdown(item["explanation"])
                if item["output"]:
                    is_text = item["language"] in ("text", "plain", "markdown")
                    st.code(str(item["output"]), language=None if is_text else item["language"], wrap_lines=is_text)

        if st.button("Clear history"):
            ss.history = []
            st.rerun()
