"""
Groq-powered Travel Planning Agent.

Replaces the deprecated `google.generativeai` package with the official `groq`
Python client using the `llama-3.1-8b-instant` model. The agent keeps the
same high-level behaviour and capabilities: context-aware planning, tool
calling, guardrails, budget estimation, and travel tips.

It also includes a fully OFFLINE, deterministic fallback planner. When no
GROQ_API_KEY is configured, or the API is rate-limited / unreachable, the agent
switches to local heuristics so it continues to produce day-wise plans, budget
estimates, and travel tips with no rate limits and no network access.
"""

import os
import json
import re
from typing import List, Dict, Any, Optional

from groq import AsyncGroq
from dotenv import load_dotenv

from .context import TravelContext
from .tools import (
    TOOL_FUNCTIONS,
    TOOL_SCHEMAS,
    get_flight_prices,
    get_hotel_options,
    update_itinerary_tool,
    create_itinerary_tool,
    get_travel_tips,
)
from .guardrails import travel_scope_guardrail, itinerary_completeness_guardrail

# Load environment variables (GROQ_API_KEY, etc.)
load_dotenv()

# ---------------------------------------------------------------------------
# Public configuration
# ---------------------------------------------------------------------------
MODEL_NAME = "llama-3.1-8b-instant"
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

SYSTEM_PROMPT = """You are an expert AI travel planner. Help users plan trips, create itineraries,
suggest destinations, estimate budgets, and manage travel logistics.

CRITICAL INSTRUCTIONS:
1. You MUST remember previous conversation context. If user says "add a day in Istanbul" or "change the hotel to something cheaper",
   you dynamically UPDATE the previous itinerary using the update tool, don't start from scratch.
2. Reference prior context: "As per your previous plan..."
3. Always include day-wise plan, budget estimate, and tips in your final response.
4. Use the available tools to fetch real/placeholder data (flights, hotels) and update itineraries.

Available tools:
- get_flight_prices: Search flights between cities
- get_hotel_options: Find hotels within budget
- create_itinerary_tool: Create new itinerary from scratch
- update_itinerary_tool: Modify existing itinerary (add/remove/relax days)
- get_travel_tips: Get travel tips for destination

When user wants a NEW trip plan, use create_itinerary_tool.
When user wants to MODIFY existing plan, use update_itinerary_tool.
When user asks for flights/hotels/tips, use the respective tool."""

# Offline activity templates (used only when the Groq API cannot be reached).
OFFLINE_ACTIVITIES = {
    "history": ["Visit the local museum", "Explore the old town", "Guided heritage walking tour"],
    "culture": ["Visit an art gallery", "Attend a traditional show", "Join a cultural workshop"],
    "food": ["Take a local food tour", "Attend a cooking class", "Browse the local market"],
    "adventure": ["Go on a day hike", "Try outdoor adventure sports", "Take a scenic tour"],
    "beach": ["Relax on the beach", "Go snorkeling", "Sail on a sunset cruise"],
    "shopping": ["Visit local markets", "Explore the shopping district", "Hunt for souvenirs"],
    "nature": ["Explore a nature park", "Visit a wildlife sanctuary", "See scenic viewpoints"],
    "relax": ["Slow brunch and true rest", "Afternoon spa / leisure", "Easy relaxed evening"],
    "default": ["Morning sightseeing", "Afternoon exploration", "Evening relaxation"],
}

OFFLINE_TIPS = {
    "packing": [
        "Pack light layers and comfortable walking shoes",
        "Bring a travel adapter and a portable power bank",
        "Pack a small first-aid kit and any prescription meds",
        "Write a packing checklist a few days before departure",
    ],
    "safety": [
        "Keep physical and digital copies of your passport and insurance",
        "Use the hotel safe for valuable items",
        "Stay aware in crowded areas and keep emergency contacts handy",
        "Share your itinerary with a trusted contact",
    ],
    "culture": [
        "Learn a few basic local phrases",
        "Research local customs and dress codes",
        "Be respectful at religious and historic sites",
        "Tip according to local customs",
    ],
    "general": [
        "Book flights and hotels in advance for better rates",
        "Try the local street food",
        "Use public transport to stretch your budget",
        "Start early to beat the crowds",
    ],
}


class GroqTravelAgent:
    """Groq / Llama based travel planning agent with tool calling and guardrails.

    Provides the same public interface as the original Gemini agent
    (run / clear_history) plus offline helpers for budget estimation and travel
    tips. When GROQ_API_KEY is missing or the API errors (429 / timeout), it
    transparently switches to a local heuristic planner.
    """

    def __init__(
        self,
        model_name: str = MODEL_NAME,
        max_tokens: int = 2500,
        temperature: float = 0.7,
    ):
        self.model = model_name
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_rounds = 5
        self.conversation_history: List[Dict[str, Any]] = []

        # Asynchronous Groq client. Stays None without an API key so the agent
        # automatically falls back to offline mode.
        self.client: Any = None
        if GROQ_API_KEY:
            try:
                self.client = AsyncGroq(api_key=GROQ_API_KEY)
            except Exception:
                self.client = None

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------
    async def run(self, user_input: str, context: TravelContext) -> str:
        """Run the agent for the given user input and mutable context."""
        # 1. Input guardrail (blocks out-of-scope requests).
        allowed, refusal = await travel_scope_guardrail(user_input, context)
        if not allowed:
            self.conversation_history.append({"role": "assistant", "content": refusal})
            return refusal

        # 2. Build the prompt with a summary of the current trip context.
        context_summary = self._build_context_summary(context)
        user_prompt = (
            f"[Current Trip Context]\n{context_summary}\n\n[User Request]\n{user_input}"
        )
        messages: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        if self.conversation_history:
            messages.extend(self.conversation_history)
        messages.append({"role": "user", "content": user_prompt})

        # 3. Obtain a response (online via Groq, offline via heuristics).
        if self.client is None:
            final_response = self._offline_response(user_input, context)
            final_response += (
                "\n\n[System Note: Running in offline heuristic mode (no GROQ_API_KEY).]"
            )
        else:
            try:
                final_response = await self._chat_with_tools(messages, context)
            except Exception as exc:
                # Covers 429 rate limits, quota exhaustion, downtime, etc.
                final_response = self._offline_response(user_input, context)
                final_response += (
                    "\n\n[System Note: Groq API unavailable / rate-limited"
                    f" ({self._short_error(exc)}). Showing the offline fallback plan.]"
                )

        if not final_response or not final_response.strip():
            final_response = self._offline_response(user_input, context)

        # 4. Remember the exchange so follow-ups stay context-aware.
        self.conversation_history.append({"role": "assistant", "content": final_response})

        # 5. Output guardrail - flag any missing required sections.
        is_valid, missing = await itinerary_completeness_guardrail(final_response, context)
        if not is_valid:
            missing_str = ", ".join(missing)
            final_response += f"\n\n[System Note: Response may be incomplete. Missing: {missing_str}]"

        return final_response

    # ------------------------------------------------------------------
    # Groq chat + tool-call loop
    # ------------------------------------------------------------------
    async def _chat_with_tools(
        self, messages: List[Dict[str, Any]], context: TravelContext
    ) -> str:
        """Run the Groq chat / tool-calling loop until no tools are requested."""
        last_message: Any = None
        for _ in range(self.max_rounds):
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            last_message = response.choices[0].message
            tool_calls = getattr(last_message, "tool_calls", None) or []

            if not tool_calls:
                return (last_message.content or "").strip()

            # Keep the assistant tool-call message in history.
            messages.append(
                {
                    "role": "assistant",
                    "content": last_message.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in tool_calls
                    ],
                }
            )

            # Execute tools and feed results back to the model.
            for tc in tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except (json.JSONDecodeError, TypeError):
                    args = {}
                result = await self._run_tool(tc.function.name, args, context)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result if isinstance(result, str) else json.dumps(result),
                    }
                )

        return (last_message.content or "").strip() if last_message else ""

    async def _run_tool(
        self, func_name: str, args: Dict[str, Any], context: TravelContext
    ) -> str:
        """Execute a named tool by name; errors are returned as text so the loop proceeds."""
        if func_name not in TOOL_FUNCTIONS:
            return f"Unknown tool: {func_name}"
        try:
            result = await TOOL_FUNCTIONS[func_name](context, **args)
            return result if isinstance(result, str) else json.dumps(result)
        except TypeError as exc:
            return f"Error calling {func_name}: {exc}"
        except Exception as exc:
            return f"Error calling {func_name}: {exc}"

    # ------------------------------------------------------------------
    # Offline heuristic fallback (no network, no rate limits)
    # ------------------------------------------------------------------
    def _offline_response(self, user_input: str, context: TravelContext) -> str:
        """Generate a real, PKR-based itinerary offline from data/<city>.json."""
        offline_plan = get_offline_plan(user_input)
        if not offline_plan.startswith("I have data for"):
            # Real JSON plan found - keep context updated.
            destination = self._extract_destination(user_input, context)
            context.destination = destination
            return offline_plan

        # No data for this city - build a small generic PKR plan.
        destination = self._extract_destination(user_input, context)
        num_days = self._extract_days(user_input, context)
        context.destination = destination
        lines = [
            f"{num_days}-Day Itinerary Plan for {destination} (PKR Budget)",
            offline_plan,
            "",
            self._budget_text(context.budget or 15000 * num_days, num_days),
        ]
        return "\n".join(lines)

    def estimate_budget(self, total_budget: float, num_days: int) -> str:
        """Public offline budget-estimation helper (kept for compatibility)."""
        return self._budget_text(total_budget, num_days)

    def _budget_text(self, budget: float, num_days: int) -> str:
        """Build a text breakdown of an estimated budget in PKR."""
        budget = float(budget)
        flights = round(budget * 0.20)
        remaining = max(budget - flights, 0)
        daily = remaining / max(num_days, 1)
        hotel = round(daily * 0.45)
        food = round(daily * 0.30)
        acts = round(daily * 0.15)
        misc = max(round(daily - hotel - food - acts), 0)
        return "\n".join(
            [
                "Budget Estimate (approx., PKR):",
                f"  - Flights (round-trip):            PKR {flights}",
                f"  - Hotels (PKR {hotel}/night x {num_days}):    PKR {hotel * num_days}",
                f"  - Food (PKR {food}/day x {num_days}):          PKR {food * num_days}",
                f"  - Activities (PKR {acts}/day x {num_days}):      PKR {acts * num_days}",
                f"  - Transport & misc (PKR {misc}/day):       PKR {misc * num_days}",
                f"  - TOTAL (estimated):              PKR {round(budget)}",
            ]
        )

    def build_travel_tips(self, destination: str, category: Optional[str] = None) -> str:
        """Public offline travel-tips helper (kept for compatibility)."""
        if category and category.lower() in OFFLINE_TIPS:
            tip_list = OFFLINE_TIPS[category.lower()]
            return "\n".join(
                [f"Travel Tips for {destination} - {category.title()} Tips:"]
                + [f"  - {tip}" for tip in tip_list]
            )
        return self._tips_text(destination)

    def _tips_text(self, destination: str) -> str:
        """Build a printable set of travel tips (offline)."""
        lines = [f"Travel Tips for {destination}:"]
        for cat, tips in OFFLINE_TIPS.items():
            lines.append(f"  - {cat.title()} Tips:")
            for tip in tips:
                lines.append(f"      - {tip}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Helper / context utilities
    # ------------------------------------------------------------------
    def _build_context_summary(self, context: TravelContext) -> str:
        """Build a readable summary of the current trip context."""
        summary = []
        if context.destination:
            summary.append(f"Destination: {context.destination}")
        if context.travel_dates:
            summary.append(f"Travel Dates: {context.travel_dates}")
        if context.budget:
            summary.append(f"Total Budget: PKR {context.budget:.0f}")
        if context.interests:
            summary.append(f"Interests: {', '.join(context.interests)}")
        if context.current_itinerary:
            summary.append(f"Current Itinerary ({len(context.current_itinerary)} days):")
            for day in context.current_itinerary:
                activities = day.get("activities", [])
                summary.append(f"  Day {day.get('day', '?')}: {', '.join(activities)}")
        return "\n".join(summary) if summary else "No previous trip context."

    @staticmethod
    def _extract_destination(text: str, context: TravelContext) -> str:
        m = re.search(r"\b(?:in|to|for|visit)\s+([A-Za-z]{2,}(?:\s+[A-Za-z]{2,})?)", text)
        if m:
            return m.group(1).strip()
        return context.destination or "your destination"

    @staticmethod
    def _extract_days(text: str, context: TravelContext) -> int:
        m = re.search(r"(\d+)\s*days?", text, re.I)
        if m:
            return max(1, int(m.group(1)))
        if context.current_itinerary:
            return len(context.current_itinerary)
        return 5

    @staticmethod
    def _extract_budget(text: str, context: TravelContext) -> Optional[float]:
        m = re.search(r"\$\s*([\d,]+)", text)
        if m:
            return float(m.group(1).replace(",", ""))
        m = re.search(r"budget\s*(?:of\s+)?\$?\s*([\d,]+)", text, re.I)
        if m:
            return float(m.group(1).replace(",", ""))
        return context.budget

    @staticmethod
    def _extract_interests(text: str, context: TravelContext) -> List[str]:
        # Strip common words before matching known interest keywords.
        lowered = text.lower()
        found = [k for k in OFFLINE_ACTIVITIES if k in lowered and k != "default"]
        if not found and context.interests:
            found = [i.strip().lower() for i in context.interests][:3]
        if not found:
            found = ["sight", "food", "culture"]
        # "sight"/"sightseeing" maps to "culture/default"
        normalized = []
        for k in found:
            if k in ("sight", "sightseeing"):
                k = "culture"
            if k not in normalized:
                normalized.append(k)
        return normalized[:3]

    @staticmethod
    def _short_error(exc: Exception) -> str:
        s = str(exc) or exc.__class__.__name__
        return (s[:120] + "...") if len(s) > 120 else s

    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []


def get_offline_plan(city):
    """Read a real, PKR-based plan from data/<city>.json for offline mode."""
    import os
    import json

    city = city.lower().strip()
    # find city name inside text
    for known in ["islamabad", "lahore", "murree", "hunza", "skardu"]:
        if known in city:
            city = known
            break

    path = f"data/{city}.json"
    if os.path.exists(path):
        with open(path) as f:
            d = json.load(f)
            # Build REAL plan from JSON
            plan = f"3-Day Plan for {d['city']} (PKR Budget)\n"
            plan += f"Day 1: {', '.join(d['places'][:2])}\n"
            plan += f"Day 2: {', '.join(d['places'][2:4])}\n"
            plan += f"Day 3: {', '.join(d['places'][4:])} + Shopping\n"
            plan += f"\nHotels: {d['hotels'][0]['name']} - {d['hotels'][0]['price_pkr']} PKR/night\n"
            plan += f"Budget per day: {d['budget_per_day_pkr']} PKR\n"
            return plan
    return "I have data for Islamabad, Lahore, Murree, Hunza, Skardu. Which city?"


# Global agent instance (used by main.py and imports).
groq_travel_agent = GroqTravelAgent()