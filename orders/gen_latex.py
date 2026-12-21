import re
from datetime import date
from pathlib import Path
from orders.text import render_latex_line

TITLE_SIZES = {
    "1": r"\Huge", "2": r"\huge", "3": r"\LARGE",
    "4": r"\Large", "5": r"\large", "6": r"\normalsize",
}
TXT_SIZES = {
    "1": r"\Huge", "2": r"\huge", "3": r"\LARGE", "4": r"\Large",
    "5": r"\large", "6": "", "7": r"\small", "8": r"\footnotesize", "9": r"\tiny",
}
ALIGN_ENV = {"c": "center", "l": "flushleft", "r": "flushright"}
MONTHS_EN = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

BORDERS = {
    "0": ("", ""),
    "1": (
        r"\usepackage{tikz,eso-pic}",
        "\\AddToShipoutPictureBG{\\begin{tikzpicture}[remember picture,overlay]\n"
        "\\draw[line width=0.6pt,{c}]([shift={(1.2cm,1.2cm)}]current page.south west)\n"
        " rectangle ([shift={(-1.2cm,-1.2cm)}]current page.north east);\n"
        "\\end{tikzpicture}}",
    ),
    "2": (
        r"\usepackage{tikz,eso-pic}",
        "\\AddToShipoutPictureBG{\\begin{tikzpicture}[remember picture,overlay]\n"
        "\\draw[line width=0.4pt,{c}]([shift={(1.2cm,1.2cm)}]current page.south west)\n"
        " rectangle ([shift={(-1.2cm,-1.2cm)}]current page.north east);\n"
        "\\draw[line width=0.4pt,{c}]([shift={(1.5cm,1.5cm)}]current page.south west)\n"
        " rectangle ([shift={(-1.5cm,-1.5cm)}]current page.north east);\n"
        "\\end{tikzpicture}}",
    ),
    "3": (
        r"\usepackage{tikz,eso-pic}",
        "\\AddToShipoutPictureBG{\\begin{tikzpicture}[remember picture,overlay]\n"
        "\\draw[line width=2pt,rounded corners=6pt,{c}]([shift={(1.2cm,1.2cm)}]current page.south west)\n"
        " rectangle ([shift={(-1.2cm,-1.2cm)}]current page.north east);\n"
        "\\end{tikzpicture}}",
    ),
    "4": (
        r"\usepackage{fancyhdr}",
        "\\pagestyle{fancy}\n\\renewcommand{\\headrulewidth}{0.4pt}\n\\renewcommand{\\footrulewidth}{0.4pt}",
    ),
    "5": (
        r"\usepackage{tikz,eso-pic}",
        "\\AddToShipoutPictureBG{\\begin{tikzpicture}[remember picture,overlay]\n"
        "\\draw[line width=4pt,{c}]([shift={(0.8cm,0.8cm)}]current page.south west)\n"
        " rectangle ([shift={(-0.8cm,-0.8cm)}]current page.north east);\n"
        "\\end{tikzpicture}}",
    ),
}

def safe_name(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip().lower()).strip("_") or "project"

def _split_cells(row: str):
    # Split on single ';' while ';;' becomes literal ';'
    cells = []
    buf = []
    i = 0
    n = len(row)
    while i < n:
        if row[i] == ";":
            if i + 1 < n and row[i + 1] == ";":
                buf.append(";")
                i += 2
            else:
                cells.append("".join(buf))
                buf.clear()
                i += 1
        else:
            buf.append(row[i])
            i += 1
    cells.append("".join(buf))
    return cells

class LatexBuffer:
    def __init__(self, doc_type: str, title: str, flags: dict, root: Path):
        if doc_type not in ("report", "article", "poster", "calendar"):
            raise ValueError(f"E-ARGS: invalid Doc type '{doc_type}'")
        self.root = root
        self.doc_type = doc_type
        self.title = title
        self.paper = flags.get("paper", "a4")
        self.pt = str(flags.get("pt", "11"))
        self.cols = str(flags.get("cols", "2" if doc_type == "article" else "1"))
        self.author = flags.get("author")
        default_out = root / "outputs" / "latex" / f"{doc_type}_{safe_name(title)}"
        self.out_dir = Path(flags["out"]) if "out" in flags else default_out
        self.hoisted = []
        self.has_bor = False
        self.body = []

        opts = [f"{self.paper}paper", f"{self.pt}pt"]
        if self.doc_type == "article" and self.cols == "2":
            opts.append("twocolumn")
        self.preamble = [
            f"\\documentclass[{','.join(opts)}]{{{doc_type}}}",
            r"\usepackage[utf8]{inputenc}",
            r"\usepackage[T1]{fontenc}",
            f"\\usepackage[{self.paper}paper,margin=2.5cm]{{geometry}}",
            r"\usepackage{amsmath,amssymb,graphicx,booktabs,float,listings,xcolor,enumitem}",
            r"\graphicspath{{figs/}}",
            "%%HOISTED%%",
            f"\\title{{{render_latex_line(title)}}}",
        ]
        if self.author:
            self.preamble.append(f"\\author{{{render_latex_line(self.author)}}}")
        self.preamble.append(r"\begin{document}")

    def apply(self, ast: dict) -> str:
        name, args, sfx, flags = ast["name"], ast["args"], ast["suffix"], ast["flags"]

        if name == "BOR":
            if self.has_bor:
                raise ValueError("E-STATE: only one BOR order is allowed per document")
            if sfx not in BORDERS:
                raise ValueError(f"E-SUFFIX: invalid BOR '{sfx}' (valid: 0..5)")
            pkg, code = BORDERS[sfx]
            color = flags.get("c", "black")
            if pkg:
                self.hoisted.append(pkg)
            if code:
                self.hoisted.append(code.replace("{c}", color))
            self.has_bor = True
            return f"% [BOR{sfx} hoisted, color={color}]"

        if name == "Title":
            m = re.fullmatch(r"([clr])?([1-6])?", sfx)
            align = m.group(1) or "c"
            lvl = m.group(2) or "1"
            lines = [render_latex_line(x) for x in args[0]]
            inner = " \\\\ ".join(lines)
            bold = "" if flags.get("plain") else r"\bfseries"
            env = ALIGN_ENV[align]
            out = f"\\begin{{{env}}}{{{TITLE_SIZES[lvl]}{bold} {inner}\\par}}\\end{{{env}}}"
            if flags.get("rule"):
                out += "\n\\noindent\\rule{\\linewidth}{0.4pt}"
            self.body.append(out)
            return out

        if name == "Sec":
            m = re.fullmatch(r"([0-4])?(u)?", sfx)
            lvl = m.group(1) or "1"
            star = "*" if m.group(2) else ""
            if lvl == "0" and self.doc_type != "report":
                raise ValueError("E-ARGS: Sec0 (\\chapter) is only valid in report documents")
            if lvl == "4" and star:
                raise ValueError("E-SUFFIX: \\paragraph* is not allowed (Sec4u)")
            cmd = {"0": "chapter", "1": "section", "2": "subsection", "3": "subsubsection", "4": "paragraph"}[lvl]
            out = f"\\{cmd}{star}{{{render_latex_line(args[0][0])}}}"
            self.body.append(out)
            return out

        if name == "Txt":
            m = re.fullmatch(r"([jlcr])?([1-9])?", sfx)
            align = m.group(1) or "j"
            sz = m.group(2) or "6"
            lines = [render_latex_line(x) for x in args[0]]
            body = " \\\\\n".join(lines)
            if flags.get("u"):
                body = f"\\underline{{{body}}}"
            if flags.get("i"):
                body = f"\\textit{{{body}}}"
            if flags.get("b"):
                body = f"\\textbf{{{body}}}"
            size_cmd = TXT_SIZES[sz]
            if size_cmd:
                body = f"{{{size_cmd} {body}}}"
            if align in ALIGN_ENV:
                env = ALIGN_ENV[align]
                out = f"\\begin{{{env}}}{body}\\end{{{env}}}\n"
            else:
                out = body + "\n"
            self.body.append(out)
            return out

        if name == "Date":
            align = sfx or "r"
            raw = args[0][0].strip()
            fmt = flags.get("fmt", "iso")
            if raw == "today":
                d = date.today()
                txt = r"\today" if fmt == "latex" else (
                    f"{d.day} {MONTHS_EN[d.month]} {d.year}" if fmt == "long" else
                    f"{d.day:02d}/{d.month:02d}/{d.year}" if fmt == "dmy" else d.isoformat()
                )
            else:
                d = date.fromisoformat(raw)
                txt = (
                    f"{d.day} {MONTHS_EN[d.month]} {d.year}" if fmt == "long" else
                    f"{d.day:02d}/{d.month:02d}/{d.year}" if fmt == "dmy" else d.isoformat()
                )
            env = ALIGN_ENV[align]
            out = f"\\begin{{{env}}}{txt}\\end{{{env}}}"
            self.body.append(out)
            return out

        if name == "Eq":
            star = "*" if sfx == "u" else ""
            if star and "id" in flags:
                raise ValueError("E-FLAG: '-id' is not allowed on unnumbered Eq (Equ)")
            raw_eq = args[0][0].strip()
            if raw_eq.startswith("@"):
                math_file = self.root / "math" / f"{raw_eq[1:]}.tex"
                if not math_file.exists():
                    raise FileNotFoundError(f"E-NOFILE: saved math not found: {math_file}")
                inner = math_file.read_text(encoding="utf-8").strip()
            else:
                inner = render_latex_line(f"${raw_eq}$").strip("$")
            lines = [f"\\begin{{equation{star}}}", inner]
            if "id" in flags:
                lines.append(f"\\label{{{flags['id']}}}")
            lines.append(f"\\end{{equation{star}}}")
            out = "\n".join(lines)
            self.body.append(out)
            return out

        if name == "Tab":
            rows = [_split_cells(r) for r in args[0]]
            ncols = len(rows[0])
            if any(len(r) != ncols for r in rows):
                raise ValueError("E-ARGS: all Tab rows must have the same number of cells")
            align = sfx or "c"
            cols = flags.get("cols", "c" * ncols)
            align_cmd = {"c": r"\centering", "l": r"\raggedright", "r": r"\raggedleft"}[align]
            lines = [r"\begin{table}[H]", align_cmd]
            if "cap" in flags:
                lines.append(f"\\caption{{{render_latex_line(flags['cap'])}}}")
            if "id" in flags:
                lines.append(f"\\label{{{flags['id']}}}")
            lines.extend([f"\\begin{{tabular}}{{{cols}}}", r"\toprule"])
            start_idx = 0
            if not flags.get("nohead"):
                hdr = " & ".join(f"\\textbf{{{render_latex_line(c)}}}" for c in rows[0]) + r" \\"
                lines.extend([hdr, r"\midrule"])
                start_idx = 1
            for r in rows[start_idx:]:
                lines.append(" & ".join(render_latex_line(c) for c in r) + r" \\")
            lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
            out = "\n".join(lines)
            self.body.append(out)
            return out

        if name == "List":
            mode = sfx or "b"
            env = "itemize" if mode == "b" else "enumerate"
            opt = r"[label=\alph*)]" if mode == "a" else ""
            lines = [f"\\begin{{{env}}}{opt}"]
            for item in args[0]:
                lines.append(f"\\item {render_latex_line(item)}")
            lines.append(f"\\end{{{env}}}")
            out = "\n".join(lines)
            self.body.append(out)
            return out

        if name == "Pg":
            out = r"\newpage"
        elif name == "Toc":
            out = r"\tableofcontents"
        elif name == "Hr":
            out = r"\noindent\rule{\linewidth}{0.4pt}"
        elif name == "Img":
            m = re.fullmatch(r"([clr])?(\d{1,3})?", sfx)
            align = m.group(1) or "c"
            w_pct = int(m.group(2) or 80)
            w_frac = max(0.05, min(1.0, w_pct / 100.0))
            img_name = args[0][0].strip()
            cap = args[1][0].strip() if len(args) == 2 else ""
            align_cmd = {"c": r"\centering", "l": r"\raggedright", "r": r"\raggedleft"}[align]
            lines = [r"\begin{figure}[H]", align_cmd]
            lines.append(f"\\includegraphics[width={w_frac:.2f}\\linewidth]{{{img_name}}}")
            if cap:
                lines.append(f"\\caption{{{render_latex_line(cap)}}}")
            if "id" in flags:
                lines.append(f"\\label{{{flags['id']}}}")
            lines.append(r"\end{figure}")
            out = "\n".join(lines)
        elif name == "Lst":
            src = args[0][0].strip()
            lang = flags.get("lang", "Python")
            cap = flags.get("cap")
            lines_opt = flags.get("lines")
            opts = [f"language={lang}", r"basicstyle=\ttfamily\small", "frame=single", "breaklines=true"]
            if cap:
                opts.append(f"caption={{{render_latex_line(cap)}}}")
            candidate = self.root / "code" / src
            if not candidate.exists():
                candidate = self.root / src
            if candidate.exists() and candidate.is_file():
                code_lines = candidate.read_text(encoding="utf-8", errors="ignore").splitlines()
                if lines_opt and "-" in lines_opt:
                    a, b = [int(x) for x in lines_opt.split("-", 1)]
                    code_lines = code_lines[max(0, a - 1):b]
                body = "\n".join(code_lines)
            else:
                body = "\n".join(args[0])
            opts_str = ",".join(opts)
            out = f"\\begin{{lstlisting}}[{opts_str}]\n{body}\n\\end{{lstlisting}}"
        elif name == "Gap":
            n = int(args[0][0])
            if not (1 <= n <= 20):
                raise ValueError("E-ARGS: Gap must be between 1 and 20")
            out = f"\\vspace{{{n}\\baselineskip}}"
        else:
            raise ValueError(f"E-TARGET: order '{name}' not yet implemented in gen_latex.py")

        self.body.append(out)
        return out

    def render(self) -> str:
        hoisted_block = "\n".join(self.hoisted)
        pre = "\n".join(self.preamble).replace("%%HOISTED%%", hoisted_block)
        return pre + "\n\n" + "\n\n".join(self.body) + "\n\n\\end{document}\n"

    def save(self) -> Path:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        tex_path = self.out_dir / "main.tex"
        tex_path.write_text(self.render(), encoding="utf-8")
        return tex_path
