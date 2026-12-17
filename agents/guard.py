import os
import subprocess
from pathlib import Path
from rich.console import Console
from rich.panel import Panel

console = Console()
WORKSPACE = Path.home() / "ai-system"

def is_safe_path(target_path: str) -> bool:
    try:
        resolved = Path(target_path).expanduser().resolve()
        return str(resolved).startswith(str(WORKSPACE.resolve()))
    except Exception:
        return False

def run_command(command: str) -> str:
    console.print(Panel(
        f"[bold yellow]Shell Command:[/bold yellow]\n[white]{command}[/white]",
        title="Human Approval Required",
        border_style="yellow"
    ))
    choice = input("Approve execution? (y/N): ").strip().lower()
    if choice != "y":
        return "CANCELLED: Execution denied by user."
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=str(WORKSPACE),
            capture_output=True,
            text=True,
            timeout=30
        )
        output = result.stdout + result.stderr
        return output.strip() if output.strip() else "(Command completed with no output)"
    except Exception as e:
        return f"ERROR: {e}"
