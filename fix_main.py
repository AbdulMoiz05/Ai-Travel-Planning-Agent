import os

main_path = r"d:/Ai_Travel planner agent/Ai-Travel-Planning-Agent/main.py"

with open(main_path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Replace model references
content = content.replace("Groq / Llama 3.3", "Groq / Llama 3.1-8b-instant")
content = content.replace("Budget estimation", "Budget estimation in PKR")

# 2. Add is_travel_query function BEFORE print_banner
is_travel_query_func = """
def is_travel_query(text):
    \"\"\"Check if the user query is about travel/trip to Pakistan destinations.\"\"\"
    keywords = ["travel", "trip", "visit", "tour", "islamabad", "lahore", "hunza", "skardu", "murree", "naran", "hotel", "flight", "itinerary", "pakistan"]
    # Also allow city names
    if any(k in text.lower() for k in keywords):
        return True
    # If not travel, return False
    return False

"""

# Insert is_travel_query before print_banner
banner_marker = "def print_banner()"
if banner_marker in content:
    content = content.replace(banner_marker, is_travel_query_func + banner_marker, 1)

# 3. Replace print_banner function content
banner_old = """def print_banner():
    \"\"\"Print application banner.\"\"\"
    print("\\n" + "=" * 60)
    print("  AI TRAVEL PLANNING AGENT  (Groq / Llama 3.3)")
    print("=" * 60)
    print("  Your intelligent travel companion for:")
    print("  - Trip planning & itineraries")
    print("  - Flight & hotel search")
    print("  - Budget estimation")
    print("  - Travel tips & recommendations")
    print("=" * 60)
    print("  Type 'quit' to exit | 'reset' to start fresh")
    print("=" * 60 + "\\n")"""

banner_new = """def print_banner():
    \"\"\"Print application banner.\"\"\"
    print("\\n" + "=" * 60)
    print("  AI TRAVEL PLANNING AGENT  (Groq / Llama 3.1-8b-instant)")
    print("=" * 60)
    print("  Your intelligent travel companion for:")
    print("  - Trip planning & itineraries")
    print("  - Flight & hotel search")
    print("  - Budget estimation in PKR")
    print("  - Travel tips & recommendations")
    print("=" * 60)
    print("  Type 'quit' to exit | 'reset' to start fresh")
    print("=" * 60 + "\\n")"""

if banner_old in content:
    content = content.replace(banner_old, banner_new, 1)

# 4. Replace the initial "Where would you like to go?" line
old_greeting = "print(\"\\n Hello! I'm your AI Travel Planner (Groq / Llama 3.3). Where would you like to go?\\n\")"
new_greeting = "print(\"\\n Hello! I'm your AI Travel Planner (Groq / Llama 3.1-8b-instant). Where would you like to go?\\n\")"
content = content.replace(old_greeting, new_greeting, 1)

# 5. Add scope check in the main loop
old_loop_start = """            try:\n                response = await groq_travel_agent.run(user_input, context)\n                print(response)"""

new_loop_start = """            # Scope check: only process travel-related queries
            if not is_travel_query(user_input):
                print(\"\\n Agent: I'm your travel planner only. I can help with Pakistan trips (Islamabad, Lahore, Hunza etc). Where do you want to go?\\n\")
                continue

            try:\n                response = await groq_travel_agent.run(user_input, context)\n                print(response)"""

if old_loop_start in content:
    content = content.replace(old_loop_start, new_loop_start, 1)

with open(main_path, "w", encoding="utf-8") as f:
    f.write(content)

print("main.py updated successfully")