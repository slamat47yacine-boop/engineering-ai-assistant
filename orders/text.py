import re

LATEX_ESC = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

GREEK = {
    "alpha": r"\alpha", "beta": r"\beta", "gamma": r"\gamma",
    "delta": r"\delta", "epsilon": r"\epsilon", "zeta": r"\zeta",
    "eta": r"\eta", "theta": r"\theta", "iota": r"\iota",
    "kappa": r"\kappa", "lambda": r"\lambda", "mu": r"\mu",
    "nu": r"\nu", "xi": r"\xi", "pi": r"\pi", "rho": r"\rho",
    "sigma": r"\sigma", "tau": r"\tau", "upsilon": r"\upsilon",
    "phi": r"\phi", "chi": r"\chi", "psi": r"\psi", "omega": r"\omega",
    "Gamma": r"\Gamma", "Delta": r"\Delta", "Theta": r"\Theta",
    "Lambda": r"\Lambda", "Xi": r"\Xi", "Pi": r"\Pi",
    "Sigma": r"\Sigma", "Phi": r"\Phi", "Psi": r"\Psi", "Omega": r"\Omega",
    "varepsilon": r"\varepsilon", "vartheta": r"\vartheta", "varphi": r"\varphi",
    "inf": r"\infty", "pm": r"\pm", "deg": r"^\circ", "ohm": r"\Omega",
}

SYM_RE = re.compile(r"(?<![A-Za-z])([A-Za-z]+)'''")

def _escape_text(t: str) -> str:
    return "".join(LATEX_ESC.get(c, c) for c in t)

def _replace_syms(t: str, in_math: bool) -> str:
    def repl(m):
        word = m.group(1)
        if word not in GREEK:
            raise ValueError(f"E-TEXT: unknown symbol '{word}'")
        tex = GREEK[word]
        if in_math:
            end = m.end()
            space = " " if end < len(t) and t[end].isalpha() else ""
            return tex + space
        return f"${tex}$"
    return SYM_RE.sub(repl, t)

def render_latex_line(line: str) -> str:
    out = []
    i = 0
    n = len(line)
    in_math = False
    buf = []

    def flush():
        chunk = "".join(buf)
        buf.clear()
        if not chunk:
            return
        if in_math:
            chunk = _replace_syms(chunk, in_math=True)
            chunk = chunk.replace("*", r"\cdot ")
            out.append(chunk)
        else:
            chunk = _escape_text(chunk)
            chunk = _replace_syms(chunk, in_math=False)
            out.append(chunk)

    while i < n:
        if line[i] == "$":
            if not in_math and i + 1 < n and line[i + 1] == "$":
                flush()
                out.append(r"\$")
                i += 2
                continue
            flush()
            out.append("$")
            in_math = not in_math
            i += 1
        else:
            buf.append(line[i])
            i += 1

    if in_math:
        raise ValueError("E-TEXT: unclosed '$' math span")
    flush()
    return "".join(out)
