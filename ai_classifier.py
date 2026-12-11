"""
ai_classifier.py
Sends a ticket to Gemini, validates the JSON answer with Pydantic,
and retries if the answer is malformed.
"""
from pathlib import Path
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import ValidationError

from models import CATEGORIES, PRIORITIES, SENTIMENTS, TEAMS, TicketClassification

from pathlib import Path

load_dotenv(dotenv_path=Path(__file__).resolve().parent / ".env")

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MAX_ATTEMPTS = 3

_client = None  # created once, on first use


def get_client():
    """Create the Gemini client the first time it is needed."""
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "your-api-key-here":
            raise RuntimeError("GEMINI_API_KEY is missing. Add it to your .env file.")
        _client = genai.Client(api_key=api_key)
    return _client


def build_prompt(ticket_text):
    """Build the instructions we send to Gemini."""
    return f"""You are a customer support triage assistant.
Read the customer ticket and classify it.

Return ONLY a JSON object with exactly these keys:
- "category": one of {CATEGORIES}
- "priority": one of {PRIORITIES}
    P1 = urgent (service down, security issue, money lost, very angry customer)
    P2 = high (important feature broken, blocked from working)
    P3 = medium (normal question or minor problem)
    P4 = low (feedback, suggestion, general info)
- "sentiment": one of {SENTIMENTS}
- "assigned_team": one of {TEAMS}
- "suggested_reply": a short, polite reply to the customer (2-4 sentences)

Do not add any other keys, comments or markdown.

Customer ticket:
\"\"\"{ticket_text}\"\"\"
"""


def call_gemini(prompt):
    """Send the prompt to Gemini and return its raw text answer."""
    response = get_client().models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",  # ask Gemini for strict JSON
            temperature=0.2,
        ),
    )
    return response.text or ""


def clean_json_text(text):
    """Remove ```json fences in case the model adds them anyway."""
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return text.strip()


def classify_ticket(ticket_text):
    """
    Classify one ticket. Returns a TicketClassification.
    Retries up to MAX_ATTEMPTS times if the JSON is broken or invalid.
    """
    prompt = build_prompt(ticket_text)
    last_error = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        raw_answer = call_gemini(prompt)
        try:
            # Parses the JSON and checks every field in one step.
            return TicketClassification.model_validate_json(clean_json_text(raw_answer))
        except ValidationError as error:
            last_error = error
            print(f"Attempt {attempt} of {MAX_ATTEMPTS}: invalid AI output")
            # Tell the model what went wrong so the next try is better.
            prompt = (
                build_prompt(ticket_text)
                + f"\n\nYour previous answer was invalid:\n{error}\n"
                + "Return ONLY a valid JSON object that follows the rules above."
            )

    raise ValueError(f"AI returned invalid output {MAX_ATTEMPTS} times: {last_error}")
