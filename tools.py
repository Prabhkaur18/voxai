"""
Tool Execution Module
Executes actions based on detected intent.
All file operations are sandboxed to the output/ directory.
"""

import os
import json
import re
import httpx
from pathlib import Path
from datetime import datetime


OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)


def execute_action(intent_result: dict, transcription: str, context: dict = None, out_dir=None) -> dict:
    """
    Route to the correct tool based on intent.
    Supports multitask — executes ALL detected intents.
    context: the previous result ({"filename", "language", "output", "history"}) for follow-ups.
    out_dir: folder to write files to (one per user session).
    """
    out_dir = Path(out_dir) if out_dir else OUTPUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    context = context or {}
    intents = intent_result.get("intents") or [intent_result.get("intent", "general_chat")]
    details = intent_result.get("details") or {}

    # Writing code already creates the file; running create_file too would overwrite the code
    if "write_code" in intents and "create_file" in intents:
        intents = [i for i in intents if i != "create_file"]
    if "edit_last" in intents:
        intents = ["edit_last"] if context.get("output") else [i for i in intents if i != "edit_last"] or ["general_chat"]

    # Single intent
    if len(intents) == 1:
        return _route(intents[0], details, transcription, context, out_dir)

    # Multitask — run all intents and combine results
    results = []
    for intent in intents:
        result = _route(intent, details, transcription, context, out_dir)
        results.append(result)

    # Combine all results into one
    combined_output = "\n\n---\n\n".join(
        [r["output"] for r in results if r.get("output")]
    )
    combined_message = " ".join([r["message"] for r in results])
    combined_files = [r["file_path"] for r in results if r.get("file_path")]

    return {
        "success": all(r["success"] for r in results),
        "action": " + ".join([r["action"] for r in results]),
        "message": combined_message,
        "output": combined_output,
        "file_path": ", ".join(combined_files) if combined_files else None,
        "language": results[0].get("language", "text"),
        "explanation": "\n".join(r.get("explanation", "") for r in results if r.get("explanation")),
    }


def _route(intent: str, details: dict, transcription: str, context: dict, out_dir: Path) -> dict:
    """Route a single intent to its handler."""
    if intent == "write_code":
        return _handle_write_code(details, transcription, out_dir)
    elif intent == "create_file":
        return _handle_create_file(details, transcription, out_dir)
    elif intent == "summarize":
        return _handle_summarize(details, transcription, out_dir)
    elif intent == "edit_last":
        return _handle_edit_last(transcription, context, out_dir)
    else:
        return _handle_chat(transcription, context)


# ─── Handlers ────────────────────────────────────────────────────────────────

def _handle_write_code(details: dict, transcription: str, out_dir: Path) -> dict:
    """Generate code and save to output/ folder."""
    language = details.get("language") or "python"
    description = details.get("description") or transcription

    # Generate code
    code, explanation = _generate_code(description, language)

    # Name the file: the suggested name, else the first function/class in the code, else "code"
    ext_map = {
        "python": "py", "javascript": "js", "typescript": "ts",
        "java": "java", "go": "go", "rust": "rs", "ruby": "rb",
        "php": "php", "bash": "sh", "c++": "cpp", "c": "c",
    }
    filename = details.get("filename")
    if not filename:
        m = re.search(r"\b(?:def|class|function|func|fn)\s+([A-Za-z_]\w*)", code)
        filename = m.group(1) if m else _generate_filename(language)
    filename = _safe_filename(filename)
    if "." not in filename:
        filename += f".{ext_map.get(language, 'py')}"
    filename = _simple_name(filename, out_dir)

    file_path = out_dir / filename
    file_path.write_text(code)

    return {
        "success": True,
        "action": "write_code → save_file",
        "message": f"Wrote the {language.capitalize()} code and saved it as {filename}.",
        "output": code,
        "explanation": explanation,
        "file_path": str(file_path),
        "filename": file_path.name,
        "language": language,
    }


def _handle_create_file(details: dict, transcription: str, out_dir: Path) -> dict:
    """Create a new file or folder in output/."""
    filename = details.get("filename") or "notes.txt"
    filename = _simple_name(_safe_filename(filename), out_dir)
    content_hint = details.get("content_hint") or ""

    # Check if it's a folder request
    text = transcription.lower()
    if "folder" in text or "directory" in text:
        folder_name = _simple_name(_extract_name(text, "folder") or filename.rpartition(".")[0] or "folder", out_dir)
        folder_path = out_dir / folder_name
        folder_path.mkdir(parents=True, exist_ok=True)
        return {
            "success": True,
            "action": "create_folder",
            "message": f"Created the folder {folder_name}.",
            "output": None,
            "file_path": str(folder_path),
            "language": None,
        }

    # Create file with optional content
    content = f"# {filename}\nCreated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    if content_hint:
        content += f"# Purpose: {content_hint}\n\n"
    content += "# Add your content here\n"

    file_path = out_dir / filename
    file_path.write_text(content)

    return {
        "success": True,
        "action": "create_file",
        "message": f"Created the file {filename}.",
        "output": content,
        "file_path": str(file_path),
        "filename": file_path.name,
        "language": "text",
    }


def _handle_summarize(details: dict, transcription: str, out_dir: Path) -> dict:
    """Summarize the provided text using LLM."""
    content = details.get("content_hint") or transcription
    summary = _generate_summary(content)

    # Save summary to output
    filename = _simple_name("summary.txt", out_dir)
    file_path = out_dir / filename
    file_path.write_text(f"SUMMARY\n{'='*40}\n{summary}\n\nORIGINAL\n{'='*40}\n{content}")

    return {
        "success": True,
        "action": "summarize_text",
        "message": f"Summarized the text and saved it as {filename}.",
        "output": summary,
        "file_path": str(file_path),
        "filename": file_path.name,
        "language": "text",
    }


def _handle_edit_last(transcription: str, context: dict, out_dir: Path) -> dict:
    """Change the file made by the previous request (follow-up like 'now add comments')."""
    filename = context.get("filename") or "edited.txt"
    language = context.get("language") or "text"
    previous = context.get("output") or ""
    system = (
        f"You edit an existing {language} file. Apply the user's change. {CODE_STYLE} "
        f"Reply with the full updated file only (no markdown fences), then a line containing exactly {EXPLAIN_MARK}, "
        "then 1 to 3 short bullet points in plain English saying what you changed."
    )
    prompt = f"Current {filename}:\n{previous}\n\nChange requested: {transcription}"
    updated = _call_llm(prompt, system)
    if not updated:
        return {
            "success": False, "action": "edit_last",
            "message": f"Couldn't update {filename}. The AI service didn't respond, so try again.",
            "output": None, "file_path": None, "language": language,
        }
    updated, explanation = _split_explanation(updated)
    file_path = out_dir / _safe_filename(filename)
    file_path.write_text(updated)
    return {
        "success": True,
        "action": "edit_last",
        "message": f"Updated {file_path.name}.",
        "output": updated,
        "explanation": explanation,
        "file_path": str(file_path),
        "filename": file_path.name,
        "language": language,
    }


def _handle_chat(transcription: str, context: dict = None) -> dict:
    """Handle general chat responses."""
    response = _chat_response(transcription, (context or {}).get("history", ""))
    return {
        "success": True,
        "action": "general_chat",
        "message": "Here's the answer.",
        "output": response,
        "file_path": None,
        "language": "text",
    }


# ─── LLM Helpers ─────────────────────────────────────────────────────────────

def _call_llm(prompt: str, system: str) -> str:
    """Call LLM — tries Groq, then Ollama, then template fallback."""
    api_key = os.getenv("GROQ_API_KEY", "")

    if api_key:
        try:
            response = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": "openai/gpt-oss-120b",
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt}
                    ],
                    "reasoning_effort": "low",
                    "max_completion_tokens": 4096,
                },
                timeout=30.0,
            )
            if response.status_code == 200:
                choice = response.json()["choices"][0]
                content = choice["message"].get("content")
                print("Groq OK; finish:", choice.get("finish_reason"), "; chars:", len(content or ""))
                if content:
                    return content
            else:
                print("Groq error:", response.status_code, response.text[:500])
        except Exception as e:
            print("Groq exception:", repr(e))
    # Try Ollama
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    try:
        model = os.getenv("OLLAMA_MODEL", "llama3.2")
        r = httpx.post(
            f"{ollama_url}/api/generate",
            json={"model": model, "prompt": f"{system}\n\n{prompt}", "stream": False},
            timeout=30.0,
        )
        if r.status_code == 200:
            return r.json()["response"]
    except Exception:
        pass

    return None


EXPLAIN_MARK = "===EXPLANATION==="

CODE_STYLE = (
    "Write clean, idiomatic code. Use a one-line docstring per function and add a comment only where "
    "the code is not obvious; never comment what a line plainly does."
)


def _split_explanation(text: str) -> tuple:
    """Split an LLM reply into (code, explanation) at EXPLAIN_MARK."""
    code, _, explanation = text.partition(EXPLAIN_MARK)
    code = re.sub(r"```\w*\n?", "", code).strip()
    return code, explanation.strip()


def _generate_code(description: str, language: str) -> tuple:
    """Generate code using LLM or template. Returns (code, explanation)."""
    system = (
        f"You are an expert {language} programmer. {CODE_STYLE} "
        f"Reply with the code only (no markdown fences), then a line containing exactly {EXPLAIN_MARK}, "
        "then 2 to 4 short bullet points in plain English explaining how the code works."
    )
    result = _call_llm(f"Write {language} code for: {description}", system)

    if result:
        return _split_explanation(result)

    # Template fallback
    templates = {
        "python": f'"""\\n{description}\\n"""\n\ndef main():\n    # TODO: implement\n    print("Hello from voice agent!")\n\nif __name__ == "__main__":\n    main()\n',
        "javascript": f'// {description}\n\nfunction main() {{\n  // TODO: implement\n  console.log("Hello from voice agent!");\n}}\n\nmain();\n',
    }
    return templates.get(language, f"# {description}\n# TODO: implement\n"), ""


def _generate_summary(text: str) -> str:
    """Generate a summary using LLM or simple truncation."""
    system = "You are a helpful assistant. Summarize the provided text concisely in 3-5 sentences."
    result = _call_llm(text, system)
    if result:
        return result
    # Fallback: first 200 chars
    return text[:200] + ("..." if len(text) > 200 else "")


def _chat_response(text: str, history: str = "") -> str:
    """Generate a conversational response."""
    system = "You are a helpful voice assistant. Give a concise, friendly response in plain sentences, without markdown."
    prompt = f"Earlier in this conversation:\n{history}\n\nUser: {text}" if history else text
    result = _call_llm(prompt, system)
    if result:
        return result
    return f"I heard: \"{text}\". I'm ready to help — try asking me to create a file or write some code!"


# ─── Utilities ───────────────────────────────────────────────────────────────

def _safe_filename(name: str) -> str:
    """Remove dangerous characters from filename."""
    name = re.sub(r"[^\w\.\-]", "_", name)
    name = name.lstrip("./")
    return name or "output_file"


def _generate_filename(language: str) -> str:
    ext_map = {"python": "py", "javascript": "js", "typescript": "ts"}
    ext = ext_map.get(language, language[:2] if language else "py")
    return f"code.{ext}"


def _simple_name(name: str, out_dir: Path) -> str:
    """Short, readable file name with no dashes or underscores: 'prime_checker.py' -> 'primeChecker.py'.
    Adds a number if the name is already used in this session (summary.txt, summary2.txt...)."""
    stem, dot, ext = name.rpartition(".")
    if not dot:
        stem, ext = name, ""
    words = [w for w in re.split(r"[^A-Za-z0-9]+", stem) if w]
    stem = (words[0].lower() + "".join(w.capitalize() for w in words[1:])) if words else "file"
    ext = re.sub(r"[^A-Za-z0-9]", "", ext).lower()
    candidate = f"{stem}.{ext}" if ext else stem
    n = 2
    while (out_dir / candidate).exists():
        candidate = f"{stem}{n}.{ext}" if ext else f"{stem}{n}"
        n += 1
    return candidate


def _extract_name(text: str, kind: str) -> str:
    """Try to extract a name after keywords like 'called', 'named'."""
    patterns = [
        rf"{kind}\s+(?:called|named)\s+['\"]?(\w+)['\"]?",
        rf"(?:called|named)\s+['\"]?(\w+)['\"]?\s+{kind}",
    ]
    for p in patterns:
        m = re.search(p, text)
        if m:
            return m.group(1)
    return None
