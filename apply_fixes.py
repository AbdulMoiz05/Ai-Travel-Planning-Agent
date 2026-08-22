import sys
sys.path.insert(0, r"d:/Ai_Travel planner agent/Ai-Travel-Planning-Agent")

# Read main.py
with open("main.py", "r", encoding="utf-8") as f:
    c = f.read()

print(f"Original length: {len(c)}")

# 1. Add is_travel_query BEFORE print_banner
marker = "def print_banner()"
if marker in c:
    cf = "\n\ndef is_travel_query(text):\n    keywords = [\"travel\", \"trip\", \"visit\", \"tour\", \"islamabad\", \"lahore\", \"hunza\", \"skardu\", \"murree\", \"naran\", \"hotel\", \"flight\", \"itinerary\", \"pakista\"]\n    if any(k in text.lower() for k in keywords):\n        return True\n    return False\n"
    c = c.replace(marker, cf + marker, 1)
    print("1. Added is_travel_query before print_banner")
else:
    print("1. marker NOT found")

# 2. Replace model references
c = c.replace("llama-3.3-70b-versatile", "llama-3.1-8b-instant")
c = c.replace("Groq / Llama 3.3", "Groq / Llama 3.1-8b-instant")
c = c.replace("Budget estimation", "Budget estimation in PKR")
print("2. Model/budget references updated")

# 3. Greeting line
c = c.replace("Hello! I'm your AI Travel Planner (Groq / Llama 3.3)", "Hello! I'm your AI Travel Planner (Groq / Llama 3.1-8b-instant)")
print("3. Greeting updated")

# 4. Scope check - add after agent print line
# Looking for: print(" Agent: ", end="", flush=True)
agent_print = '            print("\\n Agent: ", end="", flush=True)\\n'
if agent_print in c:
    scope = "\n            # Scope check: only process travel-related queries\n            if not is_travel_query(user_input):\n                print("\\n Agent: I'm your travel planner only. I can help with Pakistan trips (Islamabad, Lahore, Hunza etc). Where do you want to go?\\n")\n                continue"
    insert_pos = c.index(agent_print) + len(agent_print)
    c = c[:insert_pos] + scope + c[insert_pos:]
    print("4. Scope check inserted after agent print")
else:
    print("4. agent_print pattern NOT found")

# 5. Write back
with open("main.py", "w", encoding="utf-8") as f:
    f.write(c)

print("Done! main.py updated.")

# Verify
with open("main.py", "r", encoding="utf-8") as f:
    vc = f.read()

print()
print("Verification:")
checks = [
    ("is_travel_query", "def is_travel_query" in vc),
    ("llama-3.1-8b-instant", "llama-3.1-8b-instant" in vc),
    ("PKR budget", "Budget estimation in PKR" in vc),
    ("Scope check", "Scope check" in vc),
    ("Groq 3.1-8b", "Groq / Llama 3.1-8b-instant" in vc),
]
for name, result in checks:
    print(f"  - {name}: {'PASS' if result else 'FAIL'}")

# Test that the code runs
print()
print("Testing agent...")
from travel_agent import groq_travel_agent, TravelContext
import asyncio
ctx = TravelContext()
try:
    out = asyncio.run(groq_travel_agent.run("Islamabad 3 days budget 20000 food", ctx))
    print("Agent test: PASS")
    print(f"  Has plan: {'Day-Wise Plan' in out}")
    print(f"  Destination: {ctx.destination}")
    print(f"  Itinerary days: {len(ctx.current_itinerary)}")
except Exception as e:
    print(f"Agent test error: {e}")