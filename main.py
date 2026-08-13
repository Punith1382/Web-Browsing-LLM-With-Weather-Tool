import os
import json
from datetime import datetime
from groq import Groq
from ddgs import DDGS

# ---------------- CONFIG ----------------
VAULT = "vault"
CONVO = "AI Agents google feat/vault/conversations"
USER_FILE = "AI Agents google feat/vault/user/preferences.md"

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY environment variable not set. "
        "Get a key from https://console.groq.com/keys and set it, e.g.:\n"
        "  export GROQ_API_KEY=your_key_here"
    )

client = Groq(api_key=GROQ_API_KEY)

import requests

WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY")


def check_weather(city):
    if not WEATHER_API_KEY:
        return (
            "Weather lookups aren't configured. Set the WEATHER_API_KEY "
            "environment variable with a key from https://www.weatherapi.com/"
        )
    try:
        url = f"https://api.weatherapi.com/v1/current.json?key={WEATHER_API_KEY}&q={city}&aqi=no"
        response = requests.get(url)

        response.raise_for_status()
        data = response.json()

        condition = data["current"]["condition"]["text"]
        temp = data["current"]["temp_c"]

        return f"The current weather in {city} is {condition} with a temperature of {temp}°C."

    except requests.exceptions.RequestException as e:
        return f"Weather API error: {e}"

    except KeyError:
        return "Unexpected response format from weather API"

    except Exception as e:
        return f"Something went wrong: {e}"


# ---------------- MEMORY ----------------
def get_context():
    prefs = ""

    if os.path.exists(USER_FILE):
        with open(USER_FILE, encoding="utf-8") as f:
            prefs = f.read()

    history = ""

    if os.path.exists(CONVO):
        files = sorted(os.listdir(CONVO))[-3:]

        for f in files:
            with open(f"{CONVO}/{f}", encoding="utf-8") as file:
                history += file.read() + "\n\n"

    return f"{prefs}\n\n{history}"

def read_memory():
    return get_context()

def update_preferences(content):
    try:
        with open(USER_FILE, "a", encoding="utf-8") as f:
            f.write("\n" + content)
        return "Preferences updated successfully."
    except Exception as e:
        return f"Error: {e}"

# ---------------- TOOL: WEB SEARCH ----------------
def web_search(query):
    results = []

    try:
        with DDGS() as ddgs:
            data = list(ddgs.text(query, max_results=3))

            for r in data:
                results.append(f"{r['title']}\n{r['body']}")

    except Exception as e:
        print("ERROR (web_search):", e)

    return "\n\n".join(results) if results else "No results found."


# ---------------- TOOL DEFINITIONS ----------------
tools = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current or unknown information",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_preferences",
            "description": "Save or update user preferences, memory, or important facts about the user",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "The preference or memory to store"
                    }
                },
                "required": ["content"]
            }
        }
    },
    {
    "type": "function",
    "function": {
        "name": "read_memory",
        "description": "Read past conversations and user preferences",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    }
    },
    {
    "type": "function",
    "function": {
        "name": "check_weather",
        "description": "Get current weather for a city",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "City name"
                }
            },
            "required": ["city"]
        }
    }
}
]

# ---------------- AGENT ----------------
def ask(user_input): # latest news about AI

    messages = [
        {
            "role": "system",
            "content": """

You are a helpfull AI assistant. Use tools when needed.

example how your tool calling response will be handled in the code:
        if message.tool_calls:
            tool_call = message.tool_calls[0]

            function_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            # ---- Execute tool ----
            if function_name == "web_search":
                print("🔎 Using web search...")
                tool_result = web_search(arguments.get("query", ""))

            elif function_name == "update_preferences":
                print("💾 Updating preferences...")
                tool_result = update_preferences(arguments.get("content", ""))

            elif function_name == "read_memory":
                print("🧠 Reading memory...")
                tool_result = read_memory()
            
            elif function_name == "check_weather":
                print("🌤️ Getting weather...")
                tool_result = check_weather(arguments.get("city", ""))

            else:
                tool_result = "Unknown tool"

example ends                
"""
        },
        {
            "role": "user",
            "content": "\nUser: " + user_input
        }
    ]

    try:
        # 🔹 First call
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=tools
        )

        message = response.choices[0].message

        # 🔥 ONLY structured tool calling
        if message.tool_calls:
            tool_call = message.tool_calls[0]

            function_name = tool_call.function.name # websearch
            arguments = json.loads(tool_call.function.arguments)

            # ---- Execute tool ----
            if function_name == "web_search":
                print("🔎 Using web search...")
                tool_result = web_search(arguments.get("query", ""))

            elif function_name == "update_preferences":
                print("💾 Updating preferences...")
                tool_result = update_preferences(arguments.get("content", ""))

            elif function_name == "read_memory":
                print("🧠 Reading memory...")
                tool_result = read_memory()
            
            elif function_name == "check_weather":
                print("🌤️ Getting weather...")
                tool_result = check_weather(arguments.get("city", ""))

            else:
                tool_result = "Unknown tool"

            # ---- Send result back ----
            messages.append(message)
            
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": tool_result
            })

            messages.append({
                "role": "system",
                "content": "You are a helpful AI assistant. You have already used a tool. Use the tool result to answer the user naturally. Expand slightly with explanation, context, or suggestions depending on the situation. Do not call any more tools."
            })
            
            # 🔹 Second call
            final_response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=messages
            )

            return final_response.choices[0].message.content

        # ❌ No tool used
        return message.content

    except Exception as e:
        return f"Error: {str(e)}"


# ---------------- SAVE ----------------
def save(user, ai):
    if not os.path.exists(CONVO):
        os.makedirs(CONVO)

    filename = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".md"

    with open(f"{CONVO}/{filename}", "w", encoding="utf-8") as f:
        f.write(f"User: {user}\nAI: {ai}")


# ---------------- MAIN LOOP ----------------
def main():
    print("🤖 AI Agent Ready (type 'exit' to quit)\n")

    while True:
        user = input("You: ")

        if user.lower() == "exit":
            break

        ai = ask(user)

        print("AI:", ai)
        save(user, ai)


if __name__ == "__main__":
    main()
