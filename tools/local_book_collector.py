import os
import re
import shutil
from pathlib import Path
from rich.console import Console
from rich.panel import Panel

console = Console()
TARGET_ROOT = Path.home() / "ai-system" / "collected_books"
BOOK_EXTENSIONS = {".pdf", ".epub", ".mobi", ".djvu"}

def get_search_roots():
    roots = [Path.home()]
    win_users = Path("/mnt/c/Users")
    if win_users.exists():
        for user_dir in win_users.iterdir():
            if user_dir.is_dir() and user_dir.name not in ("Public", "Default", "Default User", "All Users"):
                for sub in ("Downloads", "Documents", "Desktop"):
                    p = user_dir / sub
                    if p.exists():
                        roots.append(p)
    return roots

def safe_name(text: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_-]+', '_', text.strip().lower()).strip('_')

def collect_local_books(keyword: str = ""):
    roots = get_search_roots()
    kw = keyword.strip().lower()
    console.print(f"[cyan]Scanning your laptop for books...[/cyan] (filter: '{kw or 'ALL'}')")

    found = []
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            # Avoid scanning our own destination folder or hidden/venv dirs
            dirnames[:] = [d for d in dirnames if not d.startswith('.') and d not in ('node_modules', '__pycache__', 'collected_books')]
            for fname in filenames:
                ext = Path(fname).suffix.lower()
                if ext in BOOK_EXTENSIONS:
                    if not kw or kw in fname.lower():
                        found.append(Path(dirpath) / fname)

    if not found:
        console.print("[yellow]No matching books found on your laptop.[/yellow]")
        return

    preview = "\n".join([f"{i+1}. {p.name}  [dim]({p.parent})[/dim]" for i, p in enumerate(found[:30])])
    if len(found) > 30:
        preview += f"\n... and {len(found) - 30} more files."

    folder_name = safe_name(kw) if kw else "all_books"
    dest_dir = TARGET_ROOT / folder_name

    console.print(Panel(
        f"{preview}\n\n[bold yellow]Total found:[/bold yellow] {len(found)}\n[bold yellow]Target folder:[/bold yellow] {dest_dir}",
        title="Local Books Found",
        border_style="cyan"
    ))

    choice = input("Copy all found books into this folder? (y/N): ").strip().lower()
    if choice != "y":
        console.print("[yellow]CANCELLED: No files were copied.[/yellow]")
        return

    dest_dir.mkdir(parents=True, exist_ok=True)
    copied = 0
    for src in found:
        dst = dest_dir / src.name
        # Avoid overwriting if two different files share the same name
        if dst.exists() and dst.stat().st_size != src.stat().st_size:
            dst = dest_dir / f"{src.stem}_{copied}{src.suffix}"
        try:
            shutil.copy2(src, dst)
            copied += 1
        except Exception as e:
            console.print(f"[red]Failed to copy {src.name}:[/red] {e}")

    console.print(f"\n[bold green]Done![/bold green] Copied {copied} book(s) into: {dest_dir}")
