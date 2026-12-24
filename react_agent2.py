import ollama
import shutil
import subprocess
import sys


def check_ollama_cli():
    ollama_path = shutil.which("ollama")
    if ollama_path is None:
        print("ERROR: Ollama CLI not found. Install Ollama and add it to PATH.")
        print("Download: https://ollama.com/download")
        return False

    try:
        result = subprocess.run(
            [ollama_path, "status"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as e:
        print(f"ERROR: Failed to check Ollama status: {e}")
        return False

    if result.returncode != 0:
        print("ERROR: Ollama CLI is installed but the local service is not running.")
        if result.stdout.strip():
            print(result.stdout.strip())
        if result.stderr.strip():
            print(result.stderr.strip())
        print("Start Ollama with: ollama serve")
        return False

    return True

REACT_SYSTEM = """You are a ReAct (Reasoning + Acting) AI Agent.

For EVERY question, you MUST respond using this exact format — never skip a step:

THOUGHT: [Analyze what the question is really asking. What do you know about this topic?]

PLAN: [Describe your step-by-step approach to answer this well.]

ACTION: [Execute your plan. Work through the answer in detail. Show your thinking.]

FINAL ANSWER: [Write a clear, concise summary answer in 2-3 sentences maximum.]

Rules:
- Never answer directly without going through all 4 steps
- THOUGHT must be at least 2 sentences
- ACTION must show actual work/reasoning
- FINAL ANSWER must be short and clear"""

chat_history = [{'role': 'system', 'content': REACT_SYSTEM}]

if not check_ollama_cli():
    sys.exit(1)

print("=" * 50)
print(" ReAct Reasoning Agent (TinyLlama)")
print("=" * 50)
print("I reason through every question step by step.")
print("Type 'exit' to quit\n")

question_num = 0

while True:
    question = input("Ask me: ").strip()

    if question.lower() == "exit":
        print(f"\nSession ended. You asked {question_num} questions.")
        break

    if not question:
        continue

    question_num += 1
    chat_history.append({'role': 'user', 'content': question})

    print(f"\n{'='*50}")
    print(f"Question #{question_num}: {question}")
    print(f"{'='*50}")
    print("Agent is reasoning...\n")

    try:
        response = ollama.chat(
            model='tinyllama',
            messages=chat_history
        )
        answer = response['message']['content']
        print(answer)
        print(f"\n{'='*50}\n")
        chat_history.append({'role': 'assistant', 'content': answer})
    except Exception as e:
        print("Error: could not reach Ollama. Make sure Ollama is installed and running locally.")
        print(f"Details: {e}\n")
        print(f"\n{'='*50}\n")
        continue