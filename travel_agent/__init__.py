"""
Travel Agent Package - Google Gemini Edition
"""

from .context import TravelContext
from .gemini_agent import gemini_travel_agent
from .tools import (
    get_flight_prices,
    get_hotel_options,
    update_itinerary_tool,
    create_itinerary_tool,
    get_travel_tips,
    TOOL_FUNCTIONS,
    TOOL_SCHEMAS
)
from .guardrails import travel_scope_guardrail, itinerary_completeness_guardrail

__all__ = [
    "TravelContext",
    "gemini_travel_agent",
    "get_flight_prices",
    "get_hotel_options",
    "update_itinerary_tool",
    "create_itinerary_tool",
    "get_travel_tips",
    "TOOL_FUNCTIONS",
    "TOOL_SCHEMAS",
    "travel_scope_guardrail",
    "itinerary_completeness_guardrail",
]
