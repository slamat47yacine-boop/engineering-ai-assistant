import re
from dataclasses import dataclass, field
from typing import Optional, Set

@dataclass(frozen=True)
class OrderSpec:
    name: str
    target: str               # "latex", "any", "web", ...
    min_args: int = 0
    max_args: int = 0
    suffix_re: Optional[str] = None
    flags: Set[str] = field(default_factory=set)
    det_class: str = "D"      # "D" deterministic, "P" prompt-deterministic

UNIVERSAL_FLAGS = {"dry"}
MATH_FLAGS = {"dry", "tex", "doc", "as", "v"}

REGISTRY = {
    # --- LaTeX Target ---
    "Doc":    OrderSpec("Doc",    "any",   2, 2, None,                     {"dry", "paper", "pt", "cols", "author", "out"}),
    "BOR":    OrderSpec("BOR",    "latex", 0, 0, r"[0-9]",                 {"dry", "c"}),
    "Title":  OrderSpec("Title",  "latex", 1, 1, r"([clr])?([1-6])?",      {"dry", "plain", "rule"}),
    "Sec":    OrderSpec("Sec",    "latex", 1, 1, r"([0-4])?(u)?",          {"dry"}),
    "Txt":    OrderSpec("Txt",    "latex", 1, 1, r"([jlcr])?([1-9])?",     {"dry", "b", "i", "u"}),
    "Date":   OrderSpec("Date",   "latex", 1, 1, r"([clr])?",              {"dry", "fmt"}),
    "Img":    OrderSpec("Img",    "latex", 1, 2, r"([clr])?(\d{1,3})?",    {"dry", "id"}),
    "Eq":     OrderSpec("Eq",     "latex", 1, 1, r"(u)?",                  {"dry", "id", "py"}),
    "Tab":    OrderSpec("Tab",    "latex", 0, 1, r"([clr])?",              {"dry", "nohead", "cols", "cap", "id", "csv"}),
    "List":   OrderSpec("List",   "latex", 1, 1, r"([bna])?",              {"dry"}),
    "Lst":    OrderSpec("Lst",    "latex", 1, 1, None,                     {"dry", "lang", "cap", "lines"}),
    "Pg":     OrderSpec("Pg",     "latex", 0, 0, None,                     {"dry"}),
    "Toc":    OrderSpec("Toc",    "latex", 0, 0, None,                     {"dry"}),
    "Gap":    OrderSpec("Gap",    "latex", 1, 1, None,                     {"dry"}),
    "Hr":     OrderSpec("Hr",     "latex", 0, 0, None,                     {"dry"}),
    "Save":   OrderSpec("Save",   "latex", 0, 0, None,                     {"dry"}),
    "Pdf":    OrderSpec("Pdf",    "latex", 0, 0, None,                     {"dry", "open"}),

    # --- Math (SymPy) ---
    "Math":   OrderSpec("Math",   "any",   1, 1, None,                     MATH_FLAGS),
    "Simp":   OrderSpec("Simp",   "any",   1, 1, r"([eft])?",              MATH_FLAGS),
    "Diff":   OrderSpec("Diff",   "any",   1, 1, r"(\d{1,2})?",            MATH_FLAGS),
    "Int":    OrderSpec("Int",    "any",   1, 2, None,                     MATH_FLAGS),
    "Solve":  OrderSpec("Solve",  "any",   1, 2, None,                     MATH_FLAGS),
    "Num":    OrderSpec("Num",    "any",   1, 1, r"(\d{1,3})?",            MATH_FLAGS),
    "Lap":    OrderSpec("Lap",    "any",   1, 1, r"(i)?",                  MATH_FLAGS),

    # --- Collect & Assets ---
    "Collect":OrderSpec("Collect","any",   1, 1, r"(pdf|epub|mobi|djvu)?(\d{1,4})?",
                        {"dry", "mode", "in", "pages", "ext", "min", "max", "top", "sort", "root", "dest", "act", "dedupe"}),
    "Put":    OrderSpec("Put",    "any",   1, 2, None,                     {"dry", "to", "mv", "over"}),
    "Pic":    OrderSpec("Pic",    "any",   1, 2, None,                     {"dry", "mv", "over"}),

    # --- Coding / Design / Simulation ---
    "Sim":    OrderSpec("Sim",    "any",   1, 1, r"([er])?",               {"dry", "dt", "t", "D", "w", "m", "K", "rho", "as", "pic"}),
    "Code":   OrderSpec("Code",   "any",   1, 1, r"(py|c|cpp|m|vhdl|sh)?", {"dry", "in", "as"}, det_class="P"),
    "Design": OrderSpec("Design", "any",   1, 1, r"([tam])?",              {"dry", "as"},       det_class="P"),
    "SimGen": OrderSpec("SimGen", "any",   1, 1, None,                     {"dry", "as"},       det_class="P"),

    # --- System ---
    "Run":    OrderSpec("Run",    "any",   1, 32, None,                    {"dry", "cwd", "t", "sh"}),
    "Ord":    OrderSpec("Ord",    "any",   1, 1, None,                     {"dry"}),
    "Help":   OrderSpec("Help",   "any",   0, 1, None,                     {"dry"}),
    "Exit":   OrderSpec("Exit",   "any",   0, 0, None,                     {"dry"}),
}

def validate(ast: dict, current_target: Optional[str] = None) -> OrderSpec:
    name = ast["name"]
    if name not in REGISTRY:
        raise ValueError(f"E-LEX: unknown order '{name}'")
    spec = REGISTRY[name]

    if spec.target != "any" and current_target != spec.target:
        raise ValueError(f"E-TARGET: '{name}' requires open target '{spec.target}' (current: {current_target})")

    n_args = len(ast["args"])
    if not (spec.min_args <= n_args <= spec.max_args):
        raise ValueError(f"E-ARGS: '{name}' expects {spec.min_args}..{spec.max_args} arg(s), got {n_args}")

    sfx = ast["suffix"]
    if sfx:
        if spec.suffix_re is None or not re.fullmatch(spec.suffix_re, sfx):
            raise ValueError(f"E-SUFFIX: invalid suffix '{sfx}' for order '{name}'")

    for k in ast["flags"]:
        if k not in spec.flags:
            raise ValueError(f"E-FLAG: unknown flag '-{k}' for order '{name}'")

    return spec
