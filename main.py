"""
AI Travel Planning Agent - Main Application
Uses Google Gemini API with context management and guardrails.
"""

import asyncio
import os
import sys
import json
from dotenv import load_dotenv

# Fix Windows console encoding for emoji
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from travel_agent import gemini_travel_agent, TravelContext

# Load environment variables
load_dotenv()

# Configuration
SESSION_DB = "travel_sessions.db"
SESSION_ID = "default_user"
ITINERARY_FILE = "itinerary.json"
CONTEXT_FILE = "context_backup.json"


def print_banner():
    """Print application banner."""
    print("\n" + "=" * 60)
    print("  AI TRAVEL PLANNING AGENT (Gemini)")
    print("=" * 60)
    print("  Your intelligent travel companion for:")
    print("  - Trip planning & itineraries")
    print("  - Flight & hotel search")
    print("  - Budget estimation")
    print("  - Travel tips & recommendations")
    print("=" * 60)
    print("  Type 'quit' to exit | 'reset' to start fresh")
    print("=" * 60 + "\n")


def load_context() -> TravelContext:
    """Load or create travel context."""
    context = TravelContext()
    
    if os.path.exists(CONTEXT_FILE):
        try:
            with open(CONTEXT_FILE, "r") as f:
                data = json.load(f)
                context.update_from_dict(data)
                print(f"[📂 Loaded previous context: {context.destination or 'New session'}]\n")
        except Exception as e:
            print(f"[⚠️ Could not load context: {e}]\n")
    
    if os.path.exists(ITINERARY_FILE):
        try:
            with open(ITINERARY_FILE, "r") as f:
                context.current_itinerary = json.load(f)
                print(f"[📋 Loaded itinerary: {len(context.current_itinerary)} days]\n")
        except Exception:
            pass
    
    return context


def save_context(context: TravelContext) -> None:
    """Save context to file."""
    try:
        with open(CONTEXT_FILE, "w") as f:
            json.dump(context.to_dict(), f, indent=2)
    except Exception as e:
        print(f"[⚠️ Could not save context: {e}]")


def save_itinerary(context: TravelContext) -> None:
    """Save itinerary to JSON file."""
    try:
        with open(ITINERARY_FILE, "w") as f:
            json.dump(context.current_itinerary, f, indent=2)
    except Exception as e:
        print(f"[⚠️ Could not save itinerary: {e}]")


async def run_conversation():
    """Main conversation loop."""
    print_banner()
    
    if not os.getenv("GOOGLE_API_KEY"):
        print("⚠️  ERROR: GOOGLE_API_KEY not found!")
        print("   Please set your API key in the .env file:\n")
        print("   GOOGLE_API_KEY=your-key-here\n")
        return
    
    context = load_context()
    
    print("🤖 Hello! I'm your AI Travel Planner (powered by Gemini). Where would you like to go?\n")
    
    while True:
        try:
            user_input = input("👤 You: ").strip()
            
            if not user_input:
                continue
            
            if user_input.lower() in {"quit", "exit", "q"}:
                save_context(context)
                save_itinerary(context)
                print("\n🤖 Safe travels! Your itinerary has been saved. Goodbye! 👋\n")
                break
            
            if user_input.lower() == "reset":
                context = TravelContext()
                gemini_travel_agent.clear_history()
                for f in [ITINERARY_FILE, CONTEXT_FILE]:
                    if os.path.exists(f):
                        os.remove(f)
                print("\n🔄 Session reset! Starting fresh.\n")
                continue
            
            if user_input.lower() == "show":
                if context.current_itinerary:
                    print(f"\n📋 Current Itinerary ({len(context.current_itinerary)} days):")
                    for day in context.current_itinerary:
                        print(f"  Day {day.get('day', '?')}: {', '.join(day.get('activities', []))}")
                    print()
                else:
                    print("\n📋 No itinerary yet. Tell me where you want to go!\n")
                continue
            
            print("\n🤖 Agent: ", end="", flush=True)
            
            try:
                response = await gemini_travel_agent.run(user_input, context)
                print(response)
                save_context(context)
                save_itinerary(context)
                
            except Exception as e:
                print(f"\n⚠️ Error: {e}\n")
            
            print()
            
        except KeyboardInterrupt:
            print("\n\n👋 Session interrupted. Goodbye!")
            save_context(context)
            save_itinerary(context)
            break
        
        except Exception as e:
            print(f"\n⚠️ Error: {e}\n")


def main():
    """Entry point."""
    asyncio.run(run_conversation())


if __name__ == "__main__":
    main()