import re
from pathlib import Path
from agents.brain import ask_ai

LANG_MAP = {
    "py": ("Python", ".py"),
    "c": ("C", ".c"),
    "cpp": ("C++", ".cpp"),
    "m": ("MATLAB", ".m"),
    "vhdl": ("VHDL", ".vhd"),
    "sh": ("Bash", ".sh"),
}

FENCE_RE = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)
TIKZ_RE = re.compile(r"(\\begin\{tikzpicture\}.*?\\end\{tikzpicture\})", re.DOTALL)

def _extract_first_code_block(text: str):
    blocks = FENCE_RE.findall(text)
    if not blocks:
        return None, 0
    return blocks[0].strip() + "\n", len(blocks)

def _find_in_code(code_dir: Path, name: str) -> Path:
    matches = sorted(code_dir.glob(f"{name}.*"))
    if not matches:
        raise FileNotFoundError(f"E-NOFILE: no file '{name}.*' found in {code_dir}")
    return matches[0]

def handle_code(ast: dict, root: Path, dry: bool = False) -> str:
    task = ast["args"][0][0]
    sfx = ast["suffix"] or "py"
    flags = ast["flags"]
    lang_name, ext = LANG_MAP[sfx]

    prompt = f"Write clean, production-ready {lang_name} code with brief usage instructions for:\n{task}"

    code_dir = root / "code"
    if "in" in flags:
        src_path = _find_in_code(code_dir, flags["in"])
        existing = src_path.read_text(encoding="utf-8", errors="ignore")
        prompt += f"\n\nEXISTING CODE (modify or extend it):\n{existing}"

    if dry:
        return f"[DRY] Prompt for Code ({lang_name}):\n{prompt}"

    reply = ask_ai(prompt)
    if "as" in flags:
        code_dir.mkdir(parents=True, exist_ok=True)
        code, count = _extract_first_code_block(reply)
        if code is None:
            return reply + "\n\n[WARN] No fenced code block found to save."
        out_path = code_dir / f"{flags['as']}{ext}"
        out_path.write_text(code, encoding="utf-8")
        note = f" ({count} blocks, saved the first)" if count > 1 else ""
        return f"{reply}\n\n[SAVED] {out_path}{note}"
    return reply

def handle_simgen(ast: dict, root: Path, dry: bool = False) -> str:
    desc = ast["args"][0][0]
    flags = ast["flags"]
    prompt = (
        "Write a complete Python simulation script using numpy/scipy/matplotlib "
        f"(with equations explained and plot generation) for:\n{desc}"
    )

    if dry:
        return f"[DRY] Prompt for SimGen:\n{prompt}"

    reply = ask_ai(prompt)
    if "as" in flags:
        code_dir = root / "code"
        code_dir.mkdir(parents=True, exist_ok=True)
        code, count = _extract_first_code_block(reply)
        if code is None:
            return reply + "\n\n[WARN] No fenced code block found to save."
        out_path = code_dir / f"{flags['as']}.py"
        out_path.write_text(code, encoding="utf-8")
        note = f" ({count} blocks, saved the first)" if count > 1 else ""
        return f"{reply}\n\n[SAVED] {out_path}{note}"
    return reply

def handle_design(ast: dict, root: Path, dry: bool = False) -> str:
    spec_text = ast["args"][0][0]
    sfx = ast["suffix"] or "t"
    flags = ast["flags"]

    if sfx == "t":
        diag = ", and optional TikZ block diagram"
    elif sfx == "a":
        diag = ", and optional ASCII block diagram"
    else:
        diag = ""

    prompt = (
        "Create a clear engineering design specification "
        f"(architecture, components, parameters{diag}) for:\n{spec_text}"
    )

    if dry:
        return f"[DRY] Prompt for Design ({sfx}):\n{prompt}"

    reply = ask_ai(prompt)
    if "as" in flags:
        designs_dir = root / "designs"
        designs_dir.mkdir(parents=True, exist_ok=True)
        md_path = designs_dir / f"{flags['as']}.md"
        md_path.write_text(reply, encoding="utf-8")
        saved = [str(md_path)]
        if sfx == "t":
            m = TIKZ_RE.search(reply)
            if m:
                tex_path = designs_dir / f"{flags['as']}.tex"
                tex_path.write_text(m.group(1) + "\n", encoding="utf-8")
                saved.append(str(tex_path))
        return f"{reply}\n\n[SAVED] " + ", ".join(saved)
    return reply
