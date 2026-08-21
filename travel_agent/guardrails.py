"""
Guardrails for the Travel Planning Agent.
Input guardrail: Blocks out-of-scope requests.
Output guardrail: Ensures itinerary contains day-wise plan, budget estimate, and tips.
Direct Google Gemini integration - no OpenAI SDK.
"""

import google.generativeai as genai
import os
from .context import TravelContext
from typing import Tuple, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# Input Guardrail Model - validates if request is travel-related
SCOPE_CHECK_PROMPT = """You are a travel scope validator. Determine if the user's request is travel-related.

IN-SCOPE (return "travel"): flights, hotels, itineraries, visas, budgets, packing, sightseeing, restaurants, transport, travel insurance, destination recommendations, travel tips, currency exchange, weather at destination.

OUT-OF-SCOPE (return "not_travel"): coding, programming, homework, politics, medical advice, legal advice, stock trading, general chat (e.g., "who is president", "what's the weather today" without travel context), math problems, creative writing, philosophy, science questions.

Return ONLY one word: "travel" or "not_travel"."""

scope_model = genai.GenerativeModel('gemini-flash-latest', system_instruction=SCOPE_CHECK_PROMPT)


# Output Guardrail Model - validates itinerary completeness
ITINERARY_VALIDATOR_PROMPT = """You are an itinerary validator. Check if the agent's response contains ALL THREE required sections:

1. DAY-WISE PLAN: A structured day-by-day itinerary with activities per day
2. BUDGET ESTIMATE: Total cost or daily budget breakdown in USD
3. TIPS: Practical travel advice, packing tips, safety tips, or cultural tips

Return ONLY a JSON object:
{
  "has_daywise_plan": true/false,
  "has_budget_estimate": true/false,
  "has_tips": true/false,
  "is_valid": true/false,
  "missing_sections": ["list of missing section names"]
}"""

validator_model = genai.GenerativeModel('gemini-flash-latest', system_instruction=ITINERARY_VALIDATOR_PROMPT)


async def travel_scope_guardrail(user_input: str, context: TravelContext) -> Tuple[bool, str]:
    """
    Input guardrail: Check if user request is travel-related.
    Returns (is_allowed, refusal_message_if_blocked)
    """
    try:
        response = scope_model.generate_content(user_input)
        result = response.text.strip().lower()
        
        if result == "not_travel":
            return False, ("I'm your dedicated travel planner. I can only help with travel-related queries "
                          "like flights, hotels, itineraries, budgets, visas, packing, sightseeing, "
                          "restaurants, transport, and travel insurance. "
                          "Please ask me something travel-related!")
        
        return True, ""
    except Exception as e:
        # On error, allow the request (fail open)
        return True, ""


async def itinerary_completeness_guardrail(agent_output: str, context: TravelContext) -> Tuple[bool, List[str]]:
    """
    Output guardrail: Check if response contains day-wise plan, budget estimate, and tips.
    Returns (is_valid, missing_sections)
    """
    import json
    import re
    try:
        response = validator_model.generate_content(agent_output)
        raw = response.text.strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = re.sub(r"^```[a-zA-Z]*\n?", "", raw)
            raw = re.sub(r"\n?```$", "", raw)

        # Extract JSON object if wrapped in text
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            raw = match.group(0)

        result = json.loads(raw)
        is_valid = result.get("is_valid", False)
        missing = result.get("missing_sections", [])
        return is_valid, missing

    except Exception as e:
        # On validation error, fail closed but continue with a lightweight heuristic
        text = agent_output.lower()
        missing = []
        if "day" not in text:
            missing.append("day-wise plan")
        if "budget" not in text and "$" not in text:
            missing.append("budget estimate")
        if "tip" not in text:
            missing.append("tips")
        return (not missing), (missing or ["validation_error"])