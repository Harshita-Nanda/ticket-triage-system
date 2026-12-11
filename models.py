"""
models.py
The Pydantic model that describes a valid AI classification.
If Gemini returns anything that does not match this shape, validation fails.
"""
from typing import Literal, get_args

from pydantic import BaseModel, Field

# The only values the AI is allowed to return for each field.
Category = Literal[
    "Billing",
    "Technical Issue",
    "Account",
    "Shipping",
    "Refund",
    "Product Inquiry",
    "Feedback",
    "Other",
]
Priority = Literal["P1", "P2", "P3", "P4"]
Sentiment = Literal["Positive", "Neutral", "Negative"]
Team = Literal[
    "Billing Team",
    "Technical Support",
    "Account Management",
    "Logistics Team",
    "Sales Team",
    "Customer Success",
]

# Plain Python lists of the allowed values (used in the prompt and the UI filters).
CATEGORIES = list(get_args(Category))
PRIORITIES = list(get_args(Priority))
SENTIMENTS = list(get_args(Sentiment))
TEAMS = list(get_args(Team))


class TicketClassification(BaseModel):
    category: Category
    priority: Priority
    sentiment: Sentiment
    assigned_team: Team
    suggested_reply: str = Field(min_length=10, max_length=1500)
