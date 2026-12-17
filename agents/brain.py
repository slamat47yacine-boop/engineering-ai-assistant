import os
import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.markdown import Markdown

load_dotenv(os.path.expanduser("~/ai-system/.env"))
console = Console()

API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = "openrouter/free"

SYSTEM_PROMPT = (
    "You are a concise, precise electrical engineering assistant. "
    "Always respond strictly in English, never in Arabic, so terminal output stays readable."
)

def ask_ai(prompt: str) -> str:
    if not API_KEY:
        return "ERROR: OPENROUTER_API_KEY is missing in ~/ai-system/.env"
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=30)
    if resp.status_code != 200:
        return f"API Error ({resp.status_code}): {resp.text}"
    data = resp.json()
    return data["choices"][0]["message"]["content"]

if __name__ == "__main__":
    console.print("[bold cyan]=== Personal AI Brain Ready (OpenRouter) ===[/bold cyan]")
    if not API_KEY:
        console.print("[yellow]Warning: Set OPENROUTER_API_KEY in ~/ai-system/.env first[/yellow]")
    else:
        reply = ask_ai("Explain Ohm's law in one short sentence.")
        console.print(Markdown(reply))
