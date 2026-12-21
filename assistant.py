from tools.doc_intel import open_in_vscode, summarize_doc, compare_docs
import sys
from pathlib import Path
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

sys.path.append(str(Path.home() / "ai-system"))

from agents.guard import run_command
from agents.brain import ask_ai
from tools.math_engine import solve_expression
from tools.local_book_collector import collect_local_books
from tools.latex_writer import generate_latex
import re
from tools.eng_tools import run_code_task, run_design_task, run_simulate_task
from orders.session import OrderSession
from orders.registry import REGISTRY

console = Console()

def main():
    root = Path(__file__).resolve().parent
    session = OrderSession(root)
    console.print(Panel.fit(
        "[bold cyan]Personal Engineering Assistant[/bold cyan]\n"
        "[white]Commands:\n"
        "• [green]/math <expr>[/green]            : Solve, simplify & differentiate (SymPy)\n"
        "• [magenta]/collect [keyword][/magenta]      : Find books on laptop & copy to one folder\n"
        "• [blue]/latex <type> <title>[/blue]   : Generate LaTeX (report|article|poster|calendar)\n"
        "• [cyan]/code <task>[/cyan]            : Generate clean code\n"
        "• [cyan]/design <spec>[/cyan]          : Engineering design & block diagram\n"
        "• [cyan]/simulate <model>[/cyan]       : Python simulation script (numpy/scipy)\n"
        "• [yellow]/cmd <cmd>[/yellow]              : Run shell command (HITL approval)\n"
        "• [red]/exit[/red]                   : Quit[/white]",
        title="ai-system"
    ))

    while True:
        try:
            user_input = input("\nYou > ").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if not user_input:
            continue
        if user_input.lower() in ("/exit", "exit", "quit"):
            console.print("[cyan]Goodbye![/cyan]")
            break

        if user_input.startswith("/math "):
            try:
                solve_expression(user_input[6:].strip())
            except Exception as e:
                console.print(f"[red]Math error:[/red] {e}")
        elif user_input == "/collect":
            collect_local_books("")
        elif user_input.startswith("/collect "):
            collect_local_books(user_input[9:].strip())
        elif user_input.startswith("/latex "):
            parts = user_input[7:].strip().split(" ", 1)
            if len(parts) < 2:
                console.print("[yellow]Usage:[/yellow] /latex <report|article|poster|calendar> <Title or Year>")
            else:
                generate_latex(parts[0], parts[1])
        elif user_input.startswith("/code "):
            run_code_task(user_input[6:].strip())
        elif user_input.startswith("/design "):
            run_design_task(user_input[8:].strip())
        elif user_input.startswith("/simulate "):
            run_simulate_task(user_input[10:].strip())
        elif user_input == "/vscode" or user_input.startswith("/vscode "):
            target = user_input[7:].strip() or "."
            open_in_vscode(target)
        elif user_input.startswith("/resume "):
            summarize_doc(user_input[8:].strip())
        elif user_input.startswith("/compare "):
            parts = user_input[9:].strip().split(" ", 1)
            if len(parts) < 2:
                console.print("[yellow]Usage:[/yellow] /compare <reference_file> <target_file>")
            else:
                compare_docs(parts[0], parts[1])
        elif user_input.startswith("/cmd "):
            output = run_command(user_input[5:].strip())
            console.print(output)
        elif re.match(r"^[A-Z][A-Za-z]*($|[{ ]|[0-9])", user_input):
            try:
                head = re.match(r"^[A-Z][A-Za-z]*", user_input).group(0)
                if head not in REGISTRY:
                    console.print(f"[red]E-LEX:[/red] unknown order '{head}'")
                elif head == "Exit":
                    console.print("[cyan]Goodbye![/cyan]")
                    break
                else:
                    res = session.execute_line(user_input)
                    if res:
                        console.print(res)
            except Exception as e:
                console.print(f"[red]Order error:[/red] {e}")
        else:
            with console.status("[cyan]Thinking...[/cyan]"):
                reply = ask_ai(user_input)
            console.print(Markdown(reply))

if __name__ == "__main__":
    main()
