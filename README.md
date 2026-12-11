# AI-Powered Customer Support Ticket Triage System

A Flask web app that reads customer support tickets and uses Google Gemini to
classify each one by **category**, **priority (P1–P4)**, **sentiment** and
**assigned team**, and to draft a **suggested reply**. Results are validated with
Pydantic, stored in SQLite, and shown in a filterable table and a Chart.js dashboard.

## Project structure

```
ticket-triage/
├── app.py               # Flask routes (pages + JSON API)
├── ai_classifier.py     # Gemini prompt, strict JSON, Pydantic validation, retry
├── models.py            # Pydantic model + allowed values
├── database.py          # SQLite helpers
├── test_backend.py      # Backend tests (Gemini is faked, no API key needed)
├── sample_tickets.csv   # Example CSV to try the upload
├── requirements.txt
├── .env.example
├── templates/
│   ├── index.html       # Triage page: single ticket, CSV upload, results table
│   └── dashboard.html   # Charts page
└── static/
    ├── css/style.css
    └── js/
        ├── main.js      # Forms, filters, table
        └── dashboard.js # Chart.js charts
```

## Setup

```bash
cd ticket-triage
python -m venv venv
# Windows: venv\Scripts\activate     Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # Windows: copy .env.example .env
# open .env and paste your key from https://aistudio.google.com/apikey

python app.py
```

Open http://127.0.0.1:5000

## Run the tests

```bash
python -m unittest test_backend.py -v
```

## How it works

1. The browser sends ticket text to `/api/classify` (or a CSV to `/api/upload`).
2. `ai_classifier.py` builds a prompt listing the only allowed values and asks
   Gemini for JSON (`response_mime_type="application/json"`).
3. `TicketClassification.model_validate_json()` checks the answer. If the JSON is
   broken or a value is not allowed (e.g. `"P9"`), the error is sent back to
   Gemini and it tries again, up to 3 attempts.
4. Valid results are saved to `tickets.db` and returned to the page.

## API

| Method | URL | Purpose |
|---|---|---|
| POST | `/api/classify` | Body `{"text": "..."}` → one classified ticket |
| POST | `/api/upload` | Form field `file` (CSV with `ticket_text` column, max 50 rows) |
| GET | `/api/tickets?category=&priority=` | List tickets, optional filters |
| GET | `/api/stats` | Counts by category, priority, sentiment |
| GET | `/api/options` | Allowed values for the filters |
