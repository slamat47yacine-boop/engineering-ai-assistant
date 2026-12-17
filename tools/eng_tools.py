from pathlib import Path
from rich.console import Console
from rich.markdown import Markdown
from agents.brain import ask_ai

console = Console()
OUT_ROOT = Path.home() / "ai-system" / "outputs"

def run_code_task(prompt: str):
    full = f"Write clean, production-ready code with brief usage instructions for:\n{prompt}"
    with console.status("[cyan]Generating code...[/cyan]"):
        reply = ask_ai(full)
    console.print(Markdown(reply))

def run_design_task(prompt: str):
    full = (
        f"Create a clear engineering design specification (architecture, components, parameters, "
        f"and optional TikZ/ASCII block diagram) for:\n{prompt}"
    )
    with console.status("[cyan]Designing...[/cyan]"):
        reply = ask_ai(full)
    console.print(Markdown(reply))

def run_simulate_task(prompt: str):
    full = (
        f"Write a complete Python simulation script using numpy/scipy/matplotlib "
        f"(with equations explained and plot generation) for:\n{prompt}"
    )
    with console.status("[cyan]Building simulation...[/cyan]"):
        reply = ask_ai(full)
    console.print(Markdown(reply))
