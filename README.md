# AI Travel Planning Agent

A conversational, context-aware travel planning agent built with the **Groq** API
(model: `llama-3.3-70b-versatile`). It remembers prior context to dynamically update
itineraries, refuses out-of-scope requests via guardrails, and can run **fully offline**
with no API key and no rate limits.

## Features

- **Context-aware planning** - Remembers prior conversations and updates it itineraries
- **Input guardrails** - Politely refuses non-travel-related requests
- **Output guardrails** - Ensures complete responses (day-wise plan + budget + tips)
- **Offline/online dual mode** - Uses Groq when GROQ_API_KEY is set, else a local planner
- **Custom tools** - Flight prices, hotels, itinerary creation/updates, travel tips

## Installation

```bash
pip install -r requirements.txt
```

## Setup

1. Get a free API key at [console.groq.com](https://console.groq.com).
2. Copy `.env` and set your key:
   ```
   GROQ_API_KEY=gsk-your-actual-key-here
   ```
   If you leave it empty, the agent still works fully offline.
3. Run the agent:
   ```bash
   python main.py
   ```

## How the model is picked

- The default model is `llama-3.3-70b-versatile` (see `MODEL_NAME` in
  `travel_agent/gemini_agent.py`).
- When `GROQ_API_KEY` is missing, or the API is rate-limited / unreachable (HTTP 429,
  quota, timeouts), the agent transparently falls back to a built-in heuristic that
  produces an itinerary, a budget estimate, and travel ideas locally - so it never
  stops working.

## Example Session

```
🤖  AI TRAVEL PLANNING AGENT  (Groq / Llama 3.3)

👤 You: Plan 5 days in Turkey, budget $2000, interested in history and food

🤖 Agent: 5-Day Itinerary Plan for Turkey
Day-Wise Plan:
  Day 1: ...
  ...
Budget Estimate (approx.):
  ...
Travel Ideas for Turkey:
  ...

👤 You: Add a day in Istanbul
🤖 Agent: Updated! ...

👤 You: Write python code for sorting
🚫 I'm your dedicated travel planner! ...

👤 You: quit
🤖 Safe travels! ...
```

## Project Structure

```
travel_agent/
├── __init__.py
├── context.py       # TravelContext dataclass
├── gemini_agent.py  # Groq/Llama agent + offline fallback
├── guardrails.py    # Offline input/output guardrails
└── tools.py         # Custom function tools + JSON schemas

main.py              # conversation loop
.env                 # GROQ_API_KEY (optional)
```

## Guardrails

### Input guardrail
- Blocks coding, homework, politics, medical advice, etc.
- Only allows travel-related queries (deterministic keyword check, offline).

### Output guardrail
- Ensures responses include day-wise plan, budget estimate, and travel ideas.
