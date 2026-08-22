"""
Guardrails for the Travel Planning Agent.

Input guardrail:    blocks out-of-scope requests.
Output guardrail:   ensures the response includes a day-wise plan, budget
                    estimate, and travel tips.

Both guardrails are implemented as deterministic, OFFLINE heuristics: they make
no network calls, need no API key, and can never hit a rate limit.
"""

from typing import Tuple, List
from .context import TravelContext

# Keywords that mark a request as travel-related (in-scope).
TRAVEL_KEYWORDS = [
    "travel",
    "trip",
    "flight",
    "flights",
    "airport",
    "airline",
    "hotel",
    "hotels",
    "accommodation",
    "stay",
    "itinerary",
    "vacation",
    "holiday",
    "destination",
    "budget",
    "visa",
    "packing",
    "pack",
    "sightseeing",
    "sight",
    "attraction",
    "attractions",
    "restaurant",
    "restaurants",
    "food",
    "transport",
    "insurance",
    "currency",
    "exchange",
    "weather",
    "tour",
    "tourist",
    "cruise",
    "beach",
    "mountains",
    "recommend",
    "places",
    "book",
    "reserve",
    "cost",
    "map",
    "abroad",
    "passport",
]

REFUSAL_MESSAGE = (
    "I'm your dedicated travel planner. I can only help with travel-related "
    "queries like flights, hotels, itineraries, budgets, visas, packing, "
    "sightseeing, restaurants, transport, and travel insurance. "
    "Please ask me something travel-related!"
)


async def travel_scope_guardrail(
    user_input: str, context: TravelContext
) -> Tuple[bool, str]:
    """Input guardrail: decide whether the request is travel-related (offline).

    Returns (allowed, refusal_message_if_blocked).
    """
    lowered = (user_input or "").lower()
    in_scope = any(keyword in lowered for keyword in TRAVEL_KEYWORDS)

    # Allow follow-up modifiers when an active trip is already in progress
    # (e.g. "add a day", "make it cheaper") so mid-planning updates work.
    if not in_scope and (
        getattr(context, "destination", None)
        or getattr(context, "current_itinerary", None)
    ):
        in_scope = True

    if in_scope:
        return True, ""
    return False, REFUSAL_MESSAGE


async def itinerary_completeness_guardrail(
    agent_output: str, context: TravelContext
) -> Tuple[bool, List[str]]:
    """Output guardrail: flag missing required sections (offline).

    Returns (is_valid, missing_sections).
    """
    text = (agent_output or "").lower()
    missing = []
    if "day" not in text:
        missing.append("day-wise plan")
    if "budget" not in text and "$" not in text:
        missing.append("budget estimate")
    if "tip" not in text:
        missing.append("travel tips")
    return (not missing), missing