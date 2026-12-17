import subprocess
from pathlib import Path
from rich.console import Console
from rich.markdown import Markdown
from agents.brain import ask_ai

console = Console()

def _read_file_text(file_path: str, max_chars: int = 12000) -> str:
    p = Path(file_path).expanduser().resolve()
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")

    if p.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(p))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n".join(pages)
    else:
        text = p.read_text(encoding="utf-8", errors="ignore")

    return text[:max_chars]

def open_in_vscode(target_path: str = "."):
    p = Path(target_path).expanduser().resolve()
    try:
        subprocess.Popen(["code", str(p)])
        console.print(f"[green]Opened in VS Code:[/green] {p}")
    except FileNotFoundError:
        console.print("[red]'code' command not found.[/red] Ensure VS Code WSL extension is installed.")

def summarize_doc(file_path: str):
    try:
        text = _read_file_text(file_path)
    except Exception as e:
        console.print(f"[red]Error reading file:[/red] {e}")
        return

    prompt = (
        "Summarize the following technical document clearly with:\n"
        "1. Main objective\n2. Key findings/formulas/methods\n3. Important conclusions.\n\n"
        f"DOCUMENT:\n{text}"
    )
    with console.status("[cyan]Summarizing document...[/cyan]"):
        reply = ask_ai(prompt)
    console.print(Markdown(reply))

def compare_docs(ref_path: str, target_path: str):
    try:
        ref_text = _read_file_text(ref_path, max_chars=8000)
        target_text = _read_file_text(target_path, max_chars=8000)
    except Exception as e:
        console.print(f"[red]Error reading files:[/red] {e}")
        return

    prompt = (
        "You are a strict engineering reviewer. Compare the TARGET document against the REFERENCE document.\n"
        "Clearly list:\n"
        "1. **Contradictions / Conflicts** (exact statements, values, equations, or conclusions that disagree).\n"
        "2. **Missing or Unverified Claims** in Target compared to Reference.\n"
        "3. **Consistent / Supported Points**.\n"
        "Be concise, objective, and cite exact numbers/terms.\n\n"
        f"=== REFERENCE ({ref_path}) ===\n{ref_text}\n\n"
        f"=== TARGET ({target_path}) ===\n{target_text}"
    )
    with console.status("[cyan]Comparing against reference...[/cyan]"):
        reply = ask_ai(prompt)
    console.print(Markdown(reply))
