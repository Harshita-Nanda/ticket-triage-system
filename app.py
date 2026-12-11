"""
app.py
Flask web server: serves the pages and the JSON API.
Run with:  python app.py
"""
import csv
import io

from flask import Flask, jsonify, render_template, request

import database
from ai_classifier import classify_ticket
from models import CATEGORIES, PRIORITIES, SENTIMENTS

app = Flask(__name__)
database.init_db()  # make sure the table exists

MAX_TICKET_LENGTH = 5000   # characters per ticket
MAX_CSV_ROWS = 50          # keeps API usage small for a student project


def validate_text(text):
    """Return an error message, or None if the text is fine."""
    if not text or not text.strip():
        return "Ticket text cannot be empty."
    if len(text) > MAX_TICKET_LENGTH:
        return f"Ticket text is too long (max {MAX_TICKET_LENGTH} characters)."
    return None


# ---------- Pages ----------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# ---------- API ----------

@app.route("/api/options")
def options():
    """Allowed values, used to fill the filter dropdowns."""
    return jsonify({"categories": CATEGORIES, "priorities": PRIORITIES, "sentiments": SENTIMENTS})


@app.route("/api/classify", methods=["POST"])
def classify_single():
    """Classify one ticket sent as JSON: {"text": "..."}"""
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")

    error = validate_text(text)
    if error:
        return jsonify({"error": error}), 400

    try:
        result = classify_ticket(text.strip())
    except Exception as e:
        return jsonify({"error": f"Classification failed: {e}"}), 502

    saved = database.save_ticket(text.strip(), result)
    return jsonify(saved), 201


@app.route("/api/upload", methods=["POST"])
def upload_csv():
    """Classify many tickets from a CSV file with a 'ticket_text' column."""
    file = request.files.get("file")
    if file is None or file.filename == "":
        return jsonify({"error": "Please choose a CSV file."}), 400
    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Only .csv files are allowed."}), 400

    content = file.read().decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames or "ticket_text" not in reader.fieldnames:
        return jsonify({"error": "The CSV must have a column named 'ticket_text'."}), 400

    rows = [row["ticket_text"] for row in reader if (row.get("ticket_text") or "").strip()]
    if not rows:
        return jsonify({"error": "The CSV has no tickets."}), 400
    if len(rows) > MAX_CSV_ROWS:
        return jsonify({"error": f"Too many rows (max {MAX_CSV_ROWS})."}), 400

    results, errors = [], []
    for row_number, text in enumerate(rows, start=1):
        error = validate_text(text)
        if error:
            errors.append({"row": row_number, "error": error})
            continue
        try:
            result = classify_ticket(text.strip())
            results.append(database.save_ticket(text.strip(), result))
        except Exception as e:
            errors.append({"row": row_number, "error": str(e)})

    return jsonify({"processed": len(results), "failed": len(errors),
                    "results": results, "errors": errors})


@app.route("/api/tickets")
def list_tickets():
    """All tickets, with optional ?category=...&priority=... filters."""
    category = request.args.get("category") or None
    priority = request.args.get("priority") or None
    return jsonify(database.get_tickets(category, priority))


@app.route("/api/stats")
def stats():
    return jsonify(database.get_stats())


if __name__ == "__main__":
    app.run(debug=True)
