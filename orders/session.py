import shlex
import subprocess
from pathlib import Path
from typing import Optional
from orders.lexer import parse_line
from orders.registry import validate
from orders.gen_latex import LatexBuffer
from orders.gen_eng import handle_code, handle_simgen, handle_design
from orders.gen_math import handle_math
from orders.gen_collect import handle_collect
from orders.gen_assets import handle_asset

class OrderSession:
    def __init__(self, root: Path):
        self.root = root
        self.target: Optional[str] = None
        self.doc: Optional[LatexBuffer] = None

    def _compile_pdf(self, tex_path: Path, open_after: bool = False) -> str:
        cmd = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", tex_path.name]
        print(f"Human Approval Required: {shlex.join(cmd)}  (in {tex_path.parent})")
        choice = input("Approve execution? (y/N): ").strip().lower()
        if choice != "y":
            return "CANCELLED: Execution denied by user."
        log = tex_path.with_suffix(".log")
        for n in range(1, 5):
            r = subprocess.run(cmd, cwd=tex_path.parent, capture_output=True, text=True, timeout=120)
            text = log.read_text(errors="replace") if log.exists() else ""
            if r.returncode != 0:
                lines = text.splitlines()
                idx = next((k for k, s in enumerate(lines) if s.startswith("!")), 0)
                raise RuntimeError("\n".join(lines[idx:idx + 8]))
            if n >= 2 and "Rerun" not in text:
                pdf = tex_path.with_suffix(".pdf")
                if open_after:
                    subprocess.run(["explorer.exe", pdf.name], cwd=tex_path.parent)
                return f"OK: {pdf} ({n} passes)"
        raise RuntimeError("pdflatex references did not stabilise after 4 passes")

    def execute_line(self, line: str) -> Optional[str]:
        ast = parse_line(line)
        if ast is None:
            return None
        name, args, sfx, flags = ast["name"], ast["args"], ast["suffix"], ast["flags"]
        is_dry = bool(flags.get("dry"))
        spec = validate(ast, current_target=self.target)

        if name == "Doc":
            if is_dry:
                return f"[DRY] Doc({args[0][0]}, {args[1][0]}) flags={flags}"
            self.doc = LatexBuffer(args[0][0], args[1][0], flags, self.root)
            self.target = "latex"
            return f"Opened LaTeX target: {self.doc.out_dir}"

        if name == "Save":
            if is_dry:
                return f"[DRY] Save -> {self.doc.out_dir / 'main.tex'}"
            p = self.doc.save()
            return f"Saved: {p}"

        if name == "Pdf":
            if is_dry:
                return f"[DRY] Pdf -> Save + pdflatex in {self.doc.out_dir}"
            p = self.doc.save()
            return self._compile_pdf(p, open_after=bool(flags.get("open")))

        if name == "Run":
            argv = [g[0] for g in args]
            if is_dry:
                return f"[DRY] Run argv={argv}"
            cwd = Path(flags["cwd"]) if "cwd" in flags else self.root
            timeout = int(flags.get("t", 30))
            print(f"Human Approval Required: {shlex.join(argv)}  (cwd={cwd})")
            if input("Approve execution? (y/N): ").strip().lower() != "y":
                return "CANCELLED: Execution denied by user."
            r = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout, shell=False)
            out = (r.stdout + r.stderr).strip()
            return out or "(Command completed with no output)"

        if name == "Ord":
            path = Path(args[0][0])
            if not path.is_absolute():
                path = self.root / path
            lines = path.read_text(encoding="utf-8").splitlines()
            # Pre-parse & validate all lines before executing anything
            sim_target = self.target
            for ln_no, raw in enumerate(lines, start=1):
                a = parse_line(raw)
                if a is None:
                    continue
                try:
                    validate(a, current_target=sim_target)
                except ValueError as e:
                    raise ValueError(f"{path.name}:{ln_no}: {e}")
                if a["name"] == "Doc":
                    sim_target = "latex"
            if is_dry:
                return f"[DRY] Ord {path.name}: all lines valid"
            out = []
            for raw in lines:
                res = self.execute_line(raw)
                if res:
                    out.append(res)
            return "\n".join(out)

        if name == "Help":
            from orders.registry import REGISTRY
            if args:
                s = REGISTRY.get(args[0][0])
                return str(s) if s else f"Unknown order: {args[0][0]}"
            return "Orders: " + ", ".join(sorted(REGISTRY))

        if name in ("Put", "Pic"):
            return handle_asset(ast, self.root, session=self)
        if name == "Collect":
            return handle_collect(ast, self.root)
        if name in ("Math", "Simp", "Diff", "Int", "Solve", "Num", "Lap"):
            return handle_math(ast, self.root, session=self)
        if name == "Code":
            return handle_code(ast, self.root, dry=is_dry)
        if name == "SimGen":
            return handle_simgen(ast, self.root, dry=is_dry)
        if name == "Design":
            return handle_design(ast, self.root, dry=is_dry)

        if spec.target == "latex":
            if is_dry:
                temp = self.doc.apply(ast)
                self.doc.body.pop()
                if name == "BOR":
                    self.doc.has_bor = False
                    self.doc.hoisted.clear()
                return f"[DRY]\n{temp}"
            return self.doc.apply(ast)

        return f"Order '{name}' parsed & validated ({spec.det_class}), handler pending."
