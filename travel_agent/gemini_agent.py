"""
Gemini-based Travel Planning Agent.
Direct Google Gemini integration with function calling, guardrails, and context management.
"""

import google.generativeai as genai
import os
import json
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from .context import TravelContext
from .tools import (
    TOOL_FUNCTIONS,
    TOOL_SCHEMAS,
    get_flight_prices,
    get_hotel_options,
    update_itinerary_tool,
    create_itinerary_tool,
    get_travel_tips
)
from .guardrails import travel_scope_guardrail, itinerary_completeness_guardrail

# Load environment variables
load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# System prompt for the travel agent
SYSTEM_PROMPT = """You are an expert AI travel planner. Help users plan trips, create itineraries, 
suggest destinations, estimate budgets, and manage travel logistics.

CRITICAL INSTRUCTIONS:
1. You MUST remember previous conversation context. If user says "add a day in Istanbul" or "change hotel to cheaper", 
   you dynamically UPDATE the previous itinerary using update_itinerary_tool, don't start from scratch.
2. Reference prior context: "As per your previous plan..." 
3. Always include day-wise plan, budget estimate, and tips in your final response.
4. Use the available tools to fetch real data (flights, hotels) and update itineraries.

Available tools:
- get_flight_prices: Search flights between cities
- get_hotel_options: Find hotels within budget
- create_itinerary_tool: Create new itinerary from scratch
- update_itinerary_tool: Modify existing itinerary (add/remove/relax days)
- get_travel_tips: Get travel tips for destination

When user wants a NEW trip plan, use create_itinerary_tool.
When user wants to MODIFY existing plan, use update_itinerary_tool.
When user asks for flights/hotels/tips, use respective tools."""


class GeminiTravelAgent:
    """Gemini-based Travel Planning Agent with function calling and guardrails."""
    
    def __init__(self, model_name: str = "gemini-flash-latest"):
        self.model = genai.GenerativeModel(
            model_name=model_name,
            system_instruction=SYSTEM_PROMPT,
            tools=TOOL_SCHEMAS
        )
        self.conversation_history: List[Dict[str, Any]] = []
    
    def _build_context_summary(self, context: TravelContext) -> str:
        """Build a context summary for the model."""
        summary = []
        
        if context.destination:
            summary.append(f"Destination: {context.destination}")
        if context.travel_dates:
            summary.append(f"Travel Dates: {context.travel_dates}")
        if context.budget:
            summary.append(f"Total Budget: ${context.budget:.2f} USD")
        if context.interests:
            summary.append(f"Interests: {', '.join(context.interests)}")
        if context.current_itinerary:
            summary.append(f"Current Itinerary ({len(context.current_itinerary)} days):")
            for day in context.current_itinerary:
                activities = day.get('activities', [])
                summary.append(f"  Day {day.get('day', '?')}: {', '.join(activities)}")
        
        return "\n".join(summary) if summary else "No previous trip context."

    async def run(self, user_input: str, context: TravelContext) -> str:
        """
        Run the agent with user input and context.
        Returns the agent's final response.
        """
        # 1. Input Guardrail - check if travel-related
        is_allowed, refusal_msg = await travel_scope_guardrail(user_input, context)
        if not is_allowed:
            return refusal_msg
        
        # 2. Build context-aware prompt
        context_summary = self._build_context_summary(context)
        
        # 3. Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "parts": [user_input]
        })
        
        # 4. Generate response with function calling loop
        try:
            # Start a chat with history (excluding current user msg, we pass it live)
            chat = self.model.start_chat(history=self.conversation_history[:-1])
            
            # Send the new message with context
            context_msg = f"[Current Trip Context]\n{context_summary}\n\n[User Request]\n{user_input}"
            response = chat.send_message(context_msg)
            
            # Loop to handle multiple rounds of function calls
            max_rounds = 5
            for _ in range(max_rounds):
                # Check if the response contains a function call
                function_calls = self._extract_function_calls(response)
                if not function_calls:
                    break
                
                # Execute each function call
                function_response_parts = []
                for func_name, func_args in function_calls:
                    if func_name in TOOL_FUNCTIONS:
                        tool_func = TOOL_FUNCTIONS[func_name]
                        try:
                            result = await tool_func(context, **func_args)
                        except TypeError as e:
                            result = f"Error calling {func_name}: {e}"
                        function_response_parts.append({
                            "function_response": {
                                "name": func_name,
                                "response": {"result": result}
                            }
                        })
                
                # Send function results back to model
                if function_response_parts:
                    response = chat.send_message(function_response_parts)
            
            # 5. Get final text response
            final_response = response.text.strip()
            
            # 6. Add to conversation history
            self.conversation_history.append({
                "role": "model",
                "parts": [final_response]
            })
            
            # 7. Output Guardrail - validate completeness
            is_valid, missing = await itinerary_completeness_guardrail(final_response, context)
            if not is_valid:
                # Add missing sections reminder
                missing_str = ", ".join(missing)
                final_response += f"\n\n[System Note: Response may be incomplete. Missing: {missing_str}]"
            
            return final_response
            
        except Exception as e:
            # Handle rate limiting gracefully
            if "429" in str(e) or "quota" in str(e).lower():
                return ("I'm experiencing high demand right now (rate limit reached). "
                        "Please try again in about a minute.")
            return f"I encountered an error: {str(e)}. Please try again."
    
    def _extract_function_calls(self, response) -> List:
        """
        Extract function_call parts from a Gemini response candidate.
        Returns a list of (function_name, args_dict) tuples.
        """
        calls = []
        try:
            for candidate in response.candidates:
                for part in candidate.content.parts:
                    if part and hasattr(part, 'function_call') and part.function_call:
                        func_name = part.function_call.name
                        func_args = dict(part.function_call.args)
                        calls.append((func_name, func_args))
        except Exception:
            pass
        return calls

    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []


# Global agent instance
gemini_travel_agent = GeminiTravelAgent()