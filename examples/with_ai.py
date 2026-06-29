"""AI-powered examples — requires OPENAI_API_KEY or ANTHROPIC_API_KEY."""

import os
import butwhy

# Set your API key before running:
# export OPENAI_API_KEY=sk-...
# or
# export ANTHROPIC_API_KEY=sk-...

if not (os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")):
    print("Set OPENAI_API_KEY or ANTHROPIC_API_KEY to run this example.")
    print("Falling back to pattern matching for demonstration.\n")

# ── AI explains a complex error ──
print("=" * 50)
print("AI-powered error explanation")
print("=" * 50)

try:
    # A more subtle error that pattern matching might not catch
    items = ["1", "2", "three", "4"]
    total = sum(int(x) for x in items)
    print(f"Total: {total}")
except ValueError as e:
    print(butwhy.explain_error(e))

# ── Using butwhy.fix() ──
print("\n" + "=" * 50)
print("butwhy.fix() — auto-fix workflow")
print("=" * 50)
print("Run this script, then when it crashes, call butwhy.fix() in interactive mode.")
print("Or set auto=True: butwhy.fix(auto=True)")

if __name__ == "__main__":
    # This will crash — call butwhy.fix() after
    data = None
    result = data.split(",")
