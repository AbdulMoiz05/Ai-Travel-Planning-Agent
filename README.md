# AI Travel Planning Agent

A conversational travel planning agent built with OpenAI Agents SDK that remembers past context to dynamically update itineraries while refusing out-of-scope requests using Guardrails.

## Features

- **Context-Aware Planning**: Remembers previous conversations and updates itineraries dynamically
- **Input Guardrails**: Politely refuses non-travel-related requests
- **Output Guardrails**: Ensures complete itineraries with day-wise plans, budgets, and tips
- **Persistent Sessions**: SQLite-backed session storage survives restarts
- **Custom Tools**: Flight prices, hotel options, itinerary management

## Installation

```bash
pip install -r requirements.txt
```

## Setup

1. Copy `.env` and add your OpenAI API key:
   ```
   OPENAI_API_KEY=sk-your-actual-key-here
   ```

2. Run the agent:
   ```bash
   python main.py
   ```

## Example Session

```
🌍  AI TRAVEL PLANNING AGENT  ✈️
============================================================

👤 You: Plan 5 days in Turkey, budget $2000, interested in history and food

🤖 Agent: 🗓️ 5-Day Itinerary for Turkey
💰 Total Budget: $2000 USD

Day 1: Visit historical museum, Food tour, Morning sightseeing
Day 2: Explore old town, Cooking class, Afternoon exploration
Day 3: Ancient ruins tour, Local market visit, Evening relaxation
Day 4: Visit historical museum, Food tour, Morning sightseeing
Day 5: Explore old town, Cooking class, Afternoon exploration

💡 Tips: Book early, keep document copies, try local food!

👤 You: Make day 3 more relaxed

🤖 Agent: ✅ Updated! Changes: Made Day 3 more relaxed. Now has 5 days.

👤 You: Add a day in Istanbul at the end

🤖 Agent: ✅ Updated! Changes: Added Day 6. Now has 6 days.

👤 You: Write python code for sorting

🤖 Agent: 🚫 I'm your dedicated travel planner! I can only help with travel-related queries.

I'm happy to assist with:
✈️ Flights and airlines
🏨 Hotels and accommodations
🗺️ Itineraries and trip planning
...

👤 You: quit

🤖 Safe travels! Your itinerary has been saved. Goodbye! 👋
```

## Project Structure

```
travel_agent/
├── __init__.py      # Package exports
├── context.py       # TravelContext dataclass
├── agent.py         # TravelPlannerAgent definition
├── guardrails.py    # Input/output guardrails
└── tools.py         # Custom function tools

main.py              # Conversation loop
requirements.txt     # Dependencies
.env                 # API key configuration
itinerary.json       # Saved itinerary (auto-generated)
travel_sessions.db   # Session database (auto-generated)
```

## Tools Available

1. **get_flight_prices** - Mock flight search between cities
2. **get_hotel_options** - Find hotels within budget
3. **create_itinerary_tool** - Create a new trip plan
4. **update_itinerary_tool** - Modify existing itinerary
5. **get_travel_tips** - Packing, safety, and cultural tips

## Guardrails

### Input Guardrail
- Blocks coding, homework, politics, medical advice, etc.
- Only allows travel-related queries

### Output Guardrail
- Ensures responses include:
  - Day-wise plan
  - Budget estimate
  - Travel tips

## License

MIT
