"""
Custom function tools for the Travel Planning Agent.
Direct Google Gemini integration - no OpenAI SDK.
"""

from typing import Dict, Any, List
from .context import TravelContext
import json
import random
import re


async def get_flight_prices(
    context: TravelContext,
    origin: str,
    destination: str,
    date: str
) -> str:
    """Get mock flight prices between two cities on a specific date."""
    context.destination = destination
    
    base_economy = random.randint(300, 800)
    base_business = base_economy + random.randint(400, 800)
    airlines = ["SkyWings", "Global Air", "TravelJet", "Atlantic Express"]
    selected_airline = random.choice(airlines)
    
    return f"""Flight Search Results: {origin} -> {destination} on {date}

Airline: {selected_airline}
- Economy Class: ${base_economy} USD
- Business Class: ${base_business} USD
- First Class: ${base_business + 500} USD
- Duration: ~{random.randint(5, 14)}h {random.randint(0, 59)}m
- Stops: {'Direct' if random.random() > 0.5 else '1 stop'}

Tip: Book early for better prices!"""


async def get_hotel_options(
    context: TravelContext,
    destination: str,
    budget_per_night: float
) -> str:
    """Find hotel options in a destination within a specified budget."""
    context.destination = destination
    if context.budget is None:
        context.budget = budget_per_night * 5
    
    hotels = []
    
    if budget_per_night >= 50:
        hotels.append({"name": f"{destination} Budget Inn", "price": 75, "rating": 3.5, "type": "Budget"})
    
    if budget_per_night >= 100:
        hotels.append({"name": f"{destination} City Center Hotel", "price": 140, "rating": 4.2, "type": "Mid-range"})
    
    if budget_per_night >= 200:
        hotels.append({"name": f"The Grand {destination}", "price": 280, "rating": 4.8, "type": "Luxury"})
    
    result = f"Hotel Options in {destination} (under ${budget_per_night}/night)\n\n"
    for hotel in hotels:
        result += f"- {hotel['name']} | Rating: {hotel['rating']}/5 | ${hotel['price']}/night | {hotel['type']}\n"
    
    result += "\nTip: Book hotels in advance during peak season!"
    return result


async def update_itinerary_tool(
    context: TravelContext,
    change_request: str
) -> str:
    """Dynamically update the existing itinerary based on a change request."""
    itinerary = context.current_itinerary
    request_lower = change_request.lower()
    changes_made = []
    
    if "add" in request_lower and "day" in request_lower:
        new_location = None
        for word in change_request.split():
            if word[0].isupper() and word.lower() not in ["day", "the", "a", "add"]:
                new_location = word
                break
        
        new_day = len(itinerary) + 1
        itinerary.append({
            "day": new_day,
            "title": f"Day {new_day}" + (f" - {new_location}" if new_location else ""),
            "activities": ["Free time", "Local exploration", "Relaxation"],
            "notes": "Added per user request"
        })
        changes_made.append(f"Added Day {new_day}")
    
    elif "remove" in request_lower or "delete" in request_lower:
        day_match = re.search(r'day\s*(\d+)', request_lower)
        if day_match:
            day_num = int(day_match.group(1))
            if 1 <= day_num <= len(itinerary):
                itinerary.pop(day_num - 1)
                for i, day in enumerate(itinerary):
                    day["day"] = i + 1
                changes_made.append(f"Removed Day {day_num}")
    
    elif "relax" in request_lower:
        day_match = re.search(r'day\s*(\d+)', request_lower)
        if day_match:
            day_num = int(day_match.group(1))
            if 1 <= day_num <= len(itinerary):
                day_plan = itinerary[day_num - 1]
                day_plan["activities"] = day_plan.get("activities", [])[:2]
                day_plan["activities"].append("Free time / Relaxation")
                changes_made.append(f"Made Day {day_num} more relaxed")
    
    if not changes_made:
        if itinerary:
            itinerary[-1]["notes"] = f"User requested: {change_request}"
            changes_made.append("Recorded change request")
        else:
            return "No itinerary exists yet. Create one first."
    
    return f"Updated! Changes: {', '.join(changes_made)}. Now has {len(itinerary)} days."


async def create_itinerary_tool(
    context: TravelContext,
    destination: str,
    num_days: int,
    interests: str,
    daily_budget: float
) -> str:
    """Create a new day-by-day itinerary from scratch."""
    # Defensive: Gemini may pass num_days as float (e.g. 5.0)
    num_days = int(num_days)
    daily_budget = float(daily_budget)
    context.destination = destination
    context.budget = daily_budget * num_days
    context.interests = [i.strip() for i in interests.split(",")]
    
    activity_templates = {
        "history": ["Visit historical museum", "Explore old town", "Ancient ruins tour"],
        "food": ["Food tour", "Cooking class", "Local market visit"],
        "adventure": ["Hiking trip", "Water sports", "Zip-lining"],
        "beach": ["Beach day", "Snorkeling", "Sunset cruise"],
        "culture": ["Art gallery visit", "Traditional show", "Cultural workshop"],
        "shopping": ["Local markets", "Shopping district", "Souvenir hunting"],
        "nature": ["Nature park", "Wildlife sanctuary", "Scenic viewpoints"]
    }
    
    itinerary = []
    interest_list = [i.strip().lower() for i in interests.split(",")]
    
    for day_num in range(1, num_days + 1):
        day_activities = []
        for interest in interest_list[:3]:
            if interest in activity_templates:
                activities = activity_templates[interest]
                day_activities.append(activities[(day_num - 1) % len(activities)])
        
        default = ["Morning sightseeing", "Afternoon exploration", "Evening relaxation"]
        while len(day_activities) < 3:
            day_activities.append(default[len(day_activities)])
        
        itinerary.append({
            "day": day_num,
            "title": f"Day {day_num} - {destination}",
            "activities": day_activities[:3],
            "estimated_cost": daily_budget
        })
    
    context.current_itinerary = itinerary
    
    result = f"{num_days}-Day Itinerary for {destination}\n"
    result += f"Total Budget: ${daily_budget * num_days:.0f} USD\n\n"
    for day in itinerary:
        result += f"Day {day['day']}: {', '.join(day['activities'])}\n"
    result += "\nTips: Book early, keep document copies, try local food!"
    return result


async def get_travel_tips(
    context: TravelContext,
    destination: str,
    category: str
) -> str:
    """Get travel tips for a specific destination and category."""
    tips_db = {
        "packing": [
            f"Pack light layers for {destination}",
            "Bring comfortable walking shoes",
            "Don't forget travel adapters",
            "Pack a small first-aid kit"
        ],
        "safety": [
            "Keep copies of passport and insurance",
            "Use hotel safes for valuables",
            "Stay aware in tourist areas",
            "Keep emergency contacts handy"
        ],
        "culture": [
            "Learn basic local phrases",
            "Research local customs",
            "Dress appropriately for religious sites",
            "Tip according to local customs"
        ],
        "general": [
            "Book accommodations in advance",
            "Try local street food",
            "Use public transport to save money",
            "Wake early to beat crowds"
        ]
    }
    
    tips = tips_db.get(category.lower(), tips_db["general"])
    result = f"Travel Tips for {destination} - {category.title()}\n\n"
    for i, tip in enumerate(tips, 1):
        result += f"  {i}. {tip}\n"
    return result


# Tool registry for Gemini function calling
TOOL_FUNCTIONS = {
    "get_flight_prices": get_flight_prices,
    "get_hotel_options": get_hotel_options,
    "update_itinerary_tool": update_itinerary_tool,
    "create_itinerary_tool": create_itinerary_tool,
    "get_travel_tips": get_travel_tips,
}

# Tool schemas for Gemini function declarations (using genai.protos.Schema)
import google.generativeai as genai
from google.generativeai.protos import FunctionDeclaration, Schema, Type

TOOL_SCHEMAS = [
    FunctionDeclaration(
        name="get_flight_prices",
        description="Get flight prices between two cities on a specific date",
        parameters=Schema(
            type=Type.OBJECT,
            properties={
                "origin": Schema(type=Type.STRING, description="Departure city or airport code"),
                "destination": Schema(type=Type.STRING, description="Arrival city or airport code"),
                "date": Schema(type=Type.STRING, description="Travel date in YYYY-MM-DD format")
            },
            required=["origin", "destination", "date"]
        )
    ),
    FunctionDeclaration(
        name="get_hotel_options",
        description="Find hotel options in a destination within a specified budget",
        parameters=Schema(
            type=Type.OBJECT,
            properties={
                "destination": Schema(type=Type.STRING, description="Destination city for hotel search"),
                "budget_per_night": Schema(type=Type.NUMBER, description="Maximum budget per night in USD")
            },
            required=["destination", "budget_per_night"]
        )
    ),
    FunctionDeclaration(
        name="update_itinerary_tool",
        description="Dynamically update the existing itinerary. Use when user wants to modify, add, or remove days.",
        parameters=Schema(
            type=Type.OBJECT,
            properties={
                "change_request": Schema(type=Type.STRING, description="Natural language change: 'make day 3 relaxed' or 'add day in Istanbul'")
            },
            required=["change_request"]
        )
    ),
    FunctionDeclaration(
        name="create_itinerary_tool",
        description="Create a new day-by-day itinerary from scratch. Use when starting a new trip plan.",
        parameters=Schema(
            type=Type.OBJECT,
            properties={
                "destination": Schema(type=Type.STRING, description="Travel destination"),
                "num_days": Schema(type=Type.INTEGER, description="Number of days for the trip"),
                "interests": Schema(type=Type.STRING, description="Comma-separated interests (e.g., 'history,food,adventure')"),
                "daily_budget": Schema(type=Type.NUMBER, description="Estimated daily budget in USD")
            },
            required=["destination", "num_days", "interests", "daily_budget"]
        )
    ),
    FunctionDeclaration(
        name="get_travel_tips",
        description="Get travel tips for a specific destination and category",
        parameters=Schema(
            type=Type.OBJECT,
            properties={
                "destination": Schema(type=Type.STRING, description="Destination for travel tips"),
                "category": Schema(type=Type.STRING, description="Type of tips: 'packing', 'safety', 'culture', or 'general'")
            },
            required=["destination", "category"]
        )
    )
]