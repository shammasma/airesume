# AI Resume Analyzer

A full-stack Flask web app that analyzes a PDF resume using a local Ollama model and returns ATS-style insights.

## Features

- Upload PDF resume (drag/drop + click)
- Local AI analysis via Ollama (`llama3.2`)
- Match score (0-100) with color coding
- Strengths, missing skills, and suggestions
- Resume summary
- Collapsible extracted text view
- Friendly error pages and loading state
- Responsive dark UI (no JS framework)

## Tech Stack

- Python 3.10+
- Flask + Jinja2
- pdfplumber
- requests
- python-dotenv
- Ollama local API

## Project Structure

- `app.py` - Flask app entry point
- `templates/` - HTML templates
- `static/css/style.css` - App styles
- `requirements.txt` - Python dependencies
- `.env.example` - Environment template

## Prerequisites

1. Install Python 3.10+
2. Install Ollama: https://ollama.com
3. Pull required model:
   ```bash
   ollama pull llama3.2
   ```

## Run Locally

1. Clone the repository and open the project folder.
2. Create a virtual environment:
   ```bash
   python -m venv .venv
   ```
3. Activate it:
   - Windows PowerShell:
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Create your env file:
   ```bash
   copy .env.example .env
   ```
6. Start the app:
   ```bash
   python app.py
   ```
7. Open `http://127.0.0.1:5000`

## Environment Variables

- `FLASK_SECRET_KEY` - Flask secret key
- `OLLAMA_URL` - Ollama chat endpoint (default: `http://localhost:11434/api/chat`)
- `OLLAMA_MODEL` - model name (default: `llama3.2`)

## Notes

- Do not commit `.env`.
- This app is stateless and does not use a database.
- If Ollama is not running, the app shows a friendly error page.
