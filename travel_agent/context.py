"""
TravelContext dataclass for managing trip state across the agent conversation.
This context is passed to tools and guardrails to maintain memory.
"""

from dataclasses import dataclass, field
from typing import Optional, List, Any
import json


@dataclass
class TravelContext:
    """
    Holds all trip state for context-aware itinerary updates.
    
    Attributes:
        destination: The travel destination city/country
        travel_dates: Date range string (e.g., "2025-06-15 to 2025-06-20")
        budget: Total budget in USD
        interests: List of user interests (e.g., ["history", "food", "adventure"])
        current_itinerary: List of day plans, each day is a dict with activities
        user_preferences: Dict of preferences (e.g., {"hotel_type": "budget", "pace": "relaxed"})
        conversation_summary: Running summary of what's been discussed
    """
    destination: Optional[str] = None
    travel_dates: Optional[str] = None
    budget: Optional[float] = None
    interests: List[str] = field(default_factory=list)
    current_itinerary: List[dict] = field(default_factory=list)
    user_preferences: dict = field(default_factory=dict)
    conversation_summary: str = ""
    
    def to_dict(self) -> dict:
        """Convert context to dictionary for serialization."""
        return {
            "destination": self.destination,
            "travel_dates": self.travel_dates,
            "budget": self.budget,
            "interests": self.interests,
            "current_itinerary": self.current_itinerary,
            "user_preferences": self.user_preferences,
            "conversation_summary": self.conversation_summary
        }
    
    def update_from_dict(self, data: dict) -> None:
        """Update context from dictionary."""
        if "destination" in data:
            self.destination = data["destination"]
        if "travel_dates" in data:
            self.travel_dates = data["travel_dates"]
        if "budget" in data:
            self.budget = data["budget"]
        if "interests" in data:
            self.interests = data["interests"]
        if "current_itinerary" in data:
            self.current_itinerary = data["current_itinerary"]
        if "user_preferences" in data:
            self.user_preferences = data["user_preferences"]
        if "conversation_summary" in data:
            self.conversation_summary = data["conversation_summary"]
    
    def get_itinerary_summary(self) -> str:
        """Get a text summary of the current itinerary."""
        if not self.current_itinerary:
            return "No itinerary created yet."
        
        summary_parts = []
        for i, day in enumerate(self.current_itinerary, 1):
            day_title = day.get("title", f"Day {i}")
            activities = day.get("activities", [])
            summary_parts.append(f"{day_title}: {', '.join(activities[:3])}")
        
        return " | ".join(summary_parts)
    
    def __str__(self) -> str:
        return (
            f"TravelContext(destination={self.destination}, "
            f"dates={self.travel_dates}, budget=${self.budget}, "
            f"days={len(self.current_itinerary)})"
        )
