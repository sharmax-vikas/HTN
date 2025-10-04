# HTN Planning Agent with Gemini (Streamlit)

An interactive Streamlit app that uses Google's Gemini to build Hierarchical Task Network (HTN) plans from natural language goals, visualize them, and dynamically replan when steps fail or context changes.

## Features
- Natural language task understanding to produce an HTN-style plan
- Structured JSON plans validated with Pydantic
- Dynamic replanning when steps are marked failed or context changes
- Optional streamed model output in the sidebar

## Quickstart

Prerequisites:
- Python 3.9+
- A Gemini API key (Google Generative AI) stored in `.env` as `GEMINI_API_KEY=...`
- `uv` package manager installed

Install and run:

```powershell
# from repo root
uv venv
uv pip install -e .

# ensure .env contains GEMINI_API_KEY
# Run the Streamlit app
streamlit run app.py
```

If `streamlit` isn't found, ensure your PowerShell session uses the `uv` venv:

```powershell
. .\.venv\Scripts\Activate.ps1
streamlit run app.py
```

## Configuration
- Environment variable: `GEMINI_API_KEY` (from `.env`)
- Model selection can be changed in the UI (defaults to `gemini-1.5-flash`)

## Project Structure
```
app.py                 # Streamlit UI
htn/
  __init__.py
  models.py            # Pydantic models for plan structures
  gemini_client.py     # Gemini wrapper and helpers
  planner.py           # Prompting, planning, and replanning logic
  utils.py             # JSON parsing, persistence helpers
```

## Notes
- The app uses structured prompting and JSON schema guidance, but models may produce invalid JSON. We attempt robust parsing and validation; you may re-run planning when parsing fails.
- For production, consider adding retries, rate limiting, and better state persistence.

## License
MIT