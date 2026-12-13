# 🌌VoxAI: Voice-Controlled AI Agent

A voice-controlled AI agent. You speak or upload audio, it transcribes the speech, works out what you want, and carries it out: writing code, creating files, summarising text or answering a question. Everything it creates is saved to a sandboxed `output/` folder.

**Live demo:** https://voxaii.streamlit.app
(Hosted on Streamlit Cloud's free tier, so the first load after a quiet period can take a moment.)

- **Demo video:** https://youtu.be/apt9DX5mSoo?si=rwHeNUOIpiQ3VhYS
- **Write-up:** [How I built a voice-controlled AI agent that listens, thinks and acts](https://medium.com/@prabhkaur1811/how-i-built-a-voice-controlled-ai-agent-that-listens-thinks-and-acts-5986aeb676ee)

Built for the Mem0 AI/ML & Generative AI Developer Intern assignment.

## Features

- **Audio input:** record with the microphone or upload a `.wav`, `.mp3` or `.mp4` file
- **Speech-to-text:** Whisper (`whisper-large-v3`) through the Groq API
- **Intent detection:** `gpt-oss-120b` on Groq decides what you asked for
- **Actions:** create files, write code, summarise text, or just chat
- **Compound commands:** several intents in one recording are detected and run together
- **Sandboxed output:** all file operations are restricted to the `output/` folder
- **Fallbacks:** if the LLM fails, it falls back to rule-based intent detection; if no Groq key is set, it falls back to local Whisper

## How it works

```
Audio input (mic / upload)
        |
Speech-to-text (Groq Whisper)
        |
Intent detection (Groq gpt-oss-120b)
        |
Tool execution
   |-- write_code    generates code and saves it to output/
   |-- create_file   creates a file or folder in output/
   |-- summarize     summarises text and saves it to output/
   '-- general_chat  conversational answer
        |
Streamlit UI (transcription, detected intent, action taken, output)
```

### Project structure

```
voxai/
|-- app.py            Streamlit UI
|-- stt.py            speech-to-text (Groq Whisper, local Whisper fallback)
|-- intent.py         intent detection (Groq gpt-oss-120b, rule-based fallback)
|-- tools.py          tool execution
|-- actions.py        file operation helpers
|-- background.png    UI background image
|-- requirements.txt
|-- .env.example
'-- output/           generated files are saved here (sandboxed)
```

## Run it locally

```bash
git clone https://github.com/Prabhkaur18/voxai.git
cd voxai
python -m venv venv
# Windows: venv\Scripts\activate    Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # then add your GROQ_API_KEY to .env
streamlit run app.py
```

Then open http://localhost:8501. You can get a free API key at [console.groq.com](https://console.groq.com).

## Example commands

| Say | Intent | What happens |
|---|---|---|
| "Create a Python file with a retry function" | `write_code` + `create_file` | Generates the code and saves it to `output/` |
| "Write a JavaScript sorting algorithm" | `write_code` | Generates the JavaScript and saves it to `output/` |
| "Create a file called notes.txt" | `create_file` | Creates the file in `output/` |
| "Summarize this: ..." | `summarize` | Summarises the text and saves it to `output/` |
| "What is machine learning?" | `general_chat` | Answers conversationally |

## Why Groq instead of running Whisper locally

The assignment suggests running a Hugging Face Whisper model locally. That needs roughly 6-10 GB of GPU memory, or 30-120 seconds per clip on CPU, plus a download of about 3 GB. To make the app work on any device, I used Groq's hosted `whisper-large-v3` and `gpt-oss-120b` instead. If no `GROQ_API_KEY` is set, speech-to-text falls back to local Whisper (`pip install openai-whisper`).

## License

MIT
