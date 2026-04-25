import json
import os
from io import BytesIO

import pdfplumber
import requests
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY", "dev-secret-key-change-me")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
FLASK_PORT = int(os.getenv("FLASK_PORT", "5000"))
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"


def extract_pdf_text(file_storage) -> str:
    """Extract all text from an uploaded PDF file."""
    try:
        pdf_bytes = file_storage.read()
        if not pdf_bytes:
            raise ValueError("Uploaded file is empty.")

        all_text = []
        with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    all_text.append(page_text.strip())

        text = "\n\n".join(all_text).strip()
        if not text:
            raise ValueError("No readable text found in the PDF.")
        return text
    except Exception as exc:
        raise RuntimeError("Failed to extract text from PDF.") from exc


def parse_ai_json(raw_content: str) -> dict:
    """Parse strict JSON payload from the model response."""
    content = raw_content.strip()

    # Handle accidental markdown fences gracefully.
    if content.startswith("```"):
        content = content.strip("`")
        content = content.replace("json", "", 1).strip()

    required_keys = {
        "match_score",
        "strengths",
        "missing_skills",
        "suggestions",
        "summary",
    }

    def is_valid_payload(candidate: dict) -> bool:
        return isinstance(candidate, dict) and required_keys.issubset(candidate.keys())

    # Fast path: valid full JSON payload.
    try:
        data = json.loads(content)
        if not is_valid_payload(data):
            missing = required_keys - set(data.keys()) if isinstance(data, dict) else required_keys
            raise ValueError(f"Missing keys in AI response: {', '.join(missing)}")
    except (json.JSONDecodeError, ValueError):
        data = None

    # Recovery path: find the first valid JSON object embedded in extra text.
    if data is None:
        decoder = json.JSONDecoder()
        start_positions = [idx for idx, ch in enumerate(content) if ch == "{"]

        for start in start_positions:
            try:
                candidate, _ = decoder.raw_decode(content[start:])
            except json.JSONDecodeError:
                continue

            if is_valid_payload(candidate):
                data = candidate
                break

    if data is None:
        raise ValueError("Could not parse a valid JSON payload from Ollama response.")

    # Normalize and validate values.
    data["match_score"] = int(max(0, min(100, int(data["match_score"]))))
    data["strengths"] = [str(item) for item in data.get("strengths", [])]
    data["missing_skills"] = [str(item) for item in data.get("missing_skills", [])]
    data["suggestions"] = [str(item) for item in data.get("suggestions", [])]
    data["summary"] = str(data.get("summary", "")).strip()

    return data


def analyze_with_ollama(resume_text: str) -> dict:
    """Send resume text to Ollama and return parsed JSON analysis."""
    system_prompt = (
        "You are an expert ATS resume reviewer. "
        "Evaluate the resume quality for modern software and data roles. "
        "Return ONLY valid JSON with no markdown, no explanation, and no extra keys. "
        "Use this exact schema and key names: "
        '{"match_score":72,"strengths":["Python"],"missing_skills":["Docker"],'
        '"suggestions":["Add measurable outcomes"],"summary":"..."}'
    )

    user_prompt = (
        f"Resume Text:\n{resume_text}\n\n"
        "Remember: return JSON only with keys match_score, strengths, "
        "missing_skills, suggestions, summary."
    )

    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "format": "json",
        "stream": False,
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ConnectionError("Unable to connect to Ollama. Make sure Ollama is running.") from exc

    data = response.json()
    content = data.get("message", {}).get("content", "")
    if not content:
        raise ValueError("Ollama returned an empty response.")

    return parse_ai_json(content)


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    resume_file = request.files.get("resume")

    if not resume_file or not resume_file.filename:
        flash("Please upload a resume PDF file.", "error")
        return redirect(url_for("index"))

    if not resume_file.filename.lower().endswith(".pdf"):
        flash("Only PDF files are supported.", "error")
        return redirect(url_for("index"))

    try:
        resume_text = extract_pdf_text(resume_file)
    except RuntimeError as exc:
        return render_template(
            "error.html",
            title="PDF Processing Error",
            message=str(exc),
        ), 400

    try:
        analysis = analyze_with_ollama(resume_text)
    except ConnectionError:
        return render_template(
            "error.html",
            title="Ollama Offline",
            message="Could not reach Ollama at http://localhost:11434. Start Ollama and try again.",
        ), 503
    except (ValueError, json.JSONDecodeError) as exc:
        return render_template(
            "error.html",
            title="AI Response Error",
            message=f"Received an invalid response from Ollama: {exc}",
        ), 502

    return render_template(
        "results.html",
        analysis=analysis,
        resume_text=resume_text,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=FLASK_PORT, debug=FLASK_DEBUG)
