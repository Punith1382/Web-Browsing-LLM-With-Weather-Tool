# Web-Browsing LLM Agent (Groq Tool Calling)

A command-line AI agent built with [Groq](https://groq.com/)'s LLM API. It uses **function/tool calling** to decide, at runtime, whether to search the web, check the weather, read its own memory, or save new information about you — then answers you directly in the terminal, with a bit of natural elaboration on top of whatever the tool returned.

## How it works

1. You type a message in the terminal.
2. The message (plus a system prompt describing the available tools) is sent to a Groq-hosted LLM (`llama-3.3-70b-versatile`).
3. The model decides whether it needs a tool:
   - **`web_search`** — searches the web (via DuckDuckGo) for current or unknown information.
   - **`check_weather`** — looks up current conditions and temperature for a named city (via WeatherAPI).
   - **`read_memory`** — reads saved user preferences and the last 3 conversation logs for context.
   - **`update_preferences`** — appends a new fact/preference about the user to a memory file.
4. If a tool is called, the agent runs the corresponding Python function locally, sends the result back to the model, and asks for a final answer — this time explicitly prompted to *expand slightly* on the raw result with context or suggestions, rather than just repeating it.
5. Every exchange is saved to disk as a timestamped Markdown file, so future conversations can be recalled via `read_memory`.

## Project structure

```
.
├── main.py              # Agent logic: memory, tools, and the chat loop
├── requirements.txt      # Python dependencies
├── .env.example           # Template for your API keys
└── vault/                  # Created automatically — stores memory & conversation logs
    ├── user/
    │   └── preferences.md
    └── conversations/
        └── YYYY-MM-DD_HH-MM-SS.md
```

> Note: the vault path is configurable at the top of `main.py` (see `VAULT`, `CONVO`, `USER_FILE`).

## Requirements

- Python 3.9+
- A free [Groq API key](https://console.groq.com/keys)
- Optional: a free [WeatherAPI key](https://www.weatherapi.com/) if you want `check_weather` to work

## Installation

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and fill in your keys:

```
GROQ_API_KEY=your_groq_key_here
WEATHER_API_KEY=your_weatherapi_key_here
```

`WEATHER_API_KEY` is optional — if you skip it, every other tool still works; `check_weather` will just tell the user it isn't configured instead of erroring.

## Usage

```bash
python main.py
```

```
🤖 AI Agent Ready (type 'exit' to quit)

You: what's the weather like in Bengaluru right now?
🌤️ Getting weather...
AI: It's currently sunny in Bengaluru at 27°C — a good day to be outside if
you had anything planned.

You: remember that I prefer short answers
💾 Updating preferences...
AI: Got it — I'll keep answers short going forward.

You: exit
```

Type `exit` at any time to quit.

## Notes & limitations

- Web search results come from DuckDuckGo via the `ddgs` library and are capped at 3 results per query — fine for quick lookups, not deep research.
- Weather data comes from WeatherAPI's free tier; city names are passed straight through, so typos or ambiguous city names may return an unexpected result or an API error.
- Memory is simple file-based storage (Markdown files), not a vector database, so retrieval is limited to your saved preferences plus the last 3 conversation logs.
- The agent only executes **one tool call per turn** — it doesn't chain multiple tool calls together in a single response (e.g. it can't check weather *and* search the web in the same turn).
- `vault/` (or wherever `CONVO`/`USER_FILE` point) is created automatically on first run and is git-ignored by default since it contains personal conversation data.

## Security note

⚠️ If you're migrating this from an earlier version of the script, double check no API key is hardcoded anywhere before pushing to GitHub. Both keys here are read exclusively from environment variables — if a key was ever committed to a public repo (even briefly), treat it as compromised and rotate it from the provider's dashboard.

## License

Add a license of your choice (e.g. MIT) here.
