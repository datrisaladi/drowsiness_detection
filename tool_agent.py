import ollama
import json
import datetime
import math
import random
import re
import sys

# =========================================================
# CHECK OLLAMA CONNECTION
# =========================================================

def check_ollama_connection():
    """Verify Ollama service is running."""
    try:
        # Attempt a simple API call
        response = ollama.list()
        return True
    except Exception as e:
        print("\n❌ ERROR: Cannot connect to Ollama service")
        print(f"Details: {str(e)}\n")
        print("SOLUTION:")
        print("1. Download Ollama: https://ollama.com/download")
        print("2. Run 'ollama serve' in a terminal")
        print("3. In another terminal, run: ollama pull qwen2.5:3b")
        print("4. Then run this script again\n")
        sys.exit(1)

check_ollama_connection()

# =========================================================
# SELECT MODEL
# =========================================================

MODEL_NAME = "qwen2.5:3b"

# Alternatives:
# MODEL_NAME = "phi3:mini"
# MODEL_NAME = "tinyllama"

# =========================================================
# TOOL DEFINITIONS
# =========================================================

def get_current_time():
 """Returns current date and time."""

 now = datetime.datetime.now()

 return now.strftime(
 "Date: %A, %d %B %Y | Time: %I:%M %p"
 )

def calculate(expression):
 """Safely evaluates math expressions."""

 try:
     safe_names = {
         k: v
         for k, v in math.__dict__.items()
         if not k.startswith("_")
     }

     result = eval(
         expression,
         {"__builtins__": {}},
         safe_names
     )

     return (
         f"Result of '{expression}' = "
         f"{round(result, 6)}"
     )

 except Exception as e:
     return f"Math error: {str(e)}"

def word_count(text):
 """Counts words, characters and sentences."""

 words = len(text.split())

 chars = len(text)

 chars_no_space = len(
text.replace(" ", "")
 )

 sentences = (
text.count(".") +
text.count("!") +
text.count("?")
 )

 return (
 f"Words: {words} | "
 f"Characters: {chars} | "
 f"Chars(no spaces): {chars_no_space} | "
 f"Sentences: {sentences}"
 )

def generate_quiz(topic):
 """Generates quiz questions."""

 questions = {

 "python": [

 "What does len() do in Python?",

 "What is the difference between a list and tuple?",

 "What is a dictionary in Python?",

 "What does import do in Python?"
 ],

 "ai": [

 "What is supervised learning?",

 "What does LLM stand for?",

 "What is overfitting?",

 "What is a neural network?"
 ],

 "general": [

 "What is RAM?",

 "What does CPU stand for?",

 "What is an API?",

 "What is open-source software?"
 ]
 }

 topic_lower = topic.lower()

 if "python" in topic_lower:
     q = random.choice(
         questions["python"]
     )

 elif (
     "ai" in topic_lower or
     "ml" in topic_lower
 ):
     q = random.choice(
         questions["ai"]
     )

 else:
     q = random.choice(
         questions["general"]
     )

 return (
 f"Quiz question on '{topic}': {q}"
 )

# =========================================================
# TOOL REGISTRY
# =========================================================

TOOLS = {

 "get_current_time":
 get_current_time,

 "calculate":
 calculate,

 "word_count":
 word_count,

 "generate_quiz":
 generate_quiz
}

# =========================================================
# SYSTEM PROMPT
# =========================================================

SYSTEM_PROMPT = """
You are an AI assistant with access to tools.

AVAILABLE TOOLS:

1. get_current_time()
- returns current date and time

2. calculate(expression)
- solves mathematical expressions

3. word_count(text)
- counts words and characters

4. generate_quiz(topic)
- generates quiz questions

IMPORTANT RULES:

- If a tool is needed, respond ONLY with JSON.
- Never explain before JSON.
- Never use markdown.
- Never use code blocks.
- JSON must always be valid.

FORMAT:

{"tool":"tool_name","args":{"arg":"value"}}

EXAMPLES:

User: what time is it?
Assistant:
{"tool":"get_current_time","args":{}}

User: calculate 25*8
Assistant:
{"tool":"calculate","args":{"expression":"25*8"}}

User: count words in hello world
Assistant:
{"tool":"word_count","args":{"text":"hello world"}}

User: give python quiz
Assistant:
{"tool":"generate_quiz","args":{"topic":"python"}}

After tool result is provided,
respond naturally and helpfully.
"""

# =========================================================
# CHAT HISTORY
# =========================================================

chat_history = [

 {
 "role": "system",
 "content": SYSTEM_PROMPT
 }
]

# =========================================================
# START SCREEN
# =========================================================

print("=" * 60)
print(f" TOOL USE AGENT ({MODEL_NAME})")
print("=" * 60)

print("Try:")
print("- What time is it?")
print("- Calculate 25*12")
print("- Count words in hello world")
print("- Give me an AI quiz")
print("- Type 'exit' to quit\n")

# =========================================================
# MAIN LOOP
# =========================================================

while True:

    user_input = input("You: ").strip()

    # =====================================================
    # EXIT
    # =====================================================

    if user_input.lower() == "exit":
        print("\nGoodbye!")
        break

    if not user_input:
        continue

    # =====================================================
    # SAVE USER MESSAGE
    # =====================================================

    chat_history.append({
        "role": "user",
        "content": user_input
    })

    # =====================================================
    # GET MODEL RESPONSE
    # =====================================================

    response = ollama.chat(
        model=MODEL_NAME,
        messages=chat_history,
        options={
            "temperature": 0
        }
    )

    raw = response["message"]["content"].strip()

    # =====================================================
    # DEBUG OUTPUT
    # =====================================================

    print("\n[RAW MODEL OUTPUT]")
    print(raw)

    tool_used = False

    # =====================================================
    # CHECK FOR TOOL CALL
    # =====================================================

    if raw.startswith("{"):
        try:
            # =================================================
            # AUTO FIX COMMON JSON ERRORS
            # =================================================

            fixed_raw = raw

            # Fix malformed args
            fixed_raw = re.sub(
                r'"args:\{\}"',
                '"args":{}',
                fixed_raw
            )

            # Fix single quotes
            fixed_raw = fixed_raw.replace(
                "'",
                '"'
            )

            # =================================================
            # DEBUG FIXED JSON
            # =================================================

            print("\n[FIXED JSON]")
            print(fixed_raw)

            # =================================================
            # PARSE JSON
            # =================================================

            call = json.loads(fixed_raw)

            tool_name = call.get(
                "tool"
            )

            args = call.get(
                "args",
                {}
            )

            # =================================================
            # EXECUTE TOOL
            # =================================================

            if tool_name in TOOLS:
                print(
                    f"\n[USING TOOL: {tool_name}]"
                )

                tool_result = TOOLS[
                    tool_name
                ](**args)

                print("\n[TOOL RESULT]")
                print(tool_result)

                # =============================================
                # SAVE TOOL CALL
                # =============================================

                chat_history.append({
                    "role": "assistant",
                    "content": fixed_raw
                })

                # =============================================
                # SEND TOOL RESULT BACK
                # =============================================

                chat_history.append({
                    "role": "user",
                    "content":
                        f"Tool result: {tool_result}. "
                        f"Now give a helpful answer."
                })

                # =============================================
                # FINAL RESPONSE
                # =============================================

                final_response = ollama.chat(
                    model=MODEL_NAME,
                    messages=chat_history,
                    options={
                        "temperature": 0
                    }
                )

                final_reply = (
                    final_response[
                        "message"
                    ]["content"]
                )

                print(
                    "\nAgent:",
                    final_reply,
                    "\n"
                )

                # =============================================
                # SAVE FINAL RESPONSE
                # =============================================

                chat_history.append({
                    "role": "assistant",
                    "content": final_reply
                })

                tool_used = True

        except Exception as e:
            print("\n[JSON ERROR]")
            print(str(e))

    # =====================================================
    # NORMAL RESPONSE
    # =====================================================

    if not tool_used:
        print("\nAgent:", raw, "\n")
        chat_history.append({
            "role": "assistant",
            "content": raw
        })