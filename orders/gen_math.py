import ast
import re
from pathlib import Path
from typing import Optional
import sympy as sp
from sympy.parsing.sympy_parser import parse_expr

ALLOWED_FUNCS = {
    "abs": sp.Abs, "sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "asin": sp.asin, "acos": sp.acos, "atan": sp.atan,
    "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "ceiling": sp.ceiling, "floor": sp.floor, "sign": sp.sign,
    "min": sp.Min, "max": sp.Max, "Heaviside": sp.Heaviside,
    "Derivative": sp.Derivative,
}
ALLOWED_CONSTS = {"pi": sp.pi, "E": sp.E, "oo": sp.oo, "Integer": sp.Integer, "Float": sp.Float, "Rational": sp.Rational, "Symbol": sp.Symbol}
ALLOWED_NODES = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Constant,
    ast.Load, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.UAdd, ast.USub,
)

GREEK_PRIME_RE = re.compile(r"\b([A-Za-z]+)'''")

def _validate_ast(expr_str: str):
    if len(expr_str) > 500:
        raise ValueError("E-MATH: expression exceeds 500 characters")
    tree = ast.parse(expr_str, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise ValueError(f"E-MATH: disallowed syntax '{type(node).__name__}'")
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            raise ValueError(f"E-MATH: disallowed identifier '{node.id}'")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in ALLOWED_FUNCS:
                raise ValueError("E-MATH: disallowed function call")
    return tree

def safe_parse(raw: str):
    s = raw.strip().replace("^", "**")
    s = re.sub(r"\binf\b", "oo", s)
    # Greek/word''' -> plain symbol name
    s = GREEK_PRIME_RE.sub(lambda m: m.group(1), s)
    tree = _validate_ast(s)
    local_dict = dict(ALLOWED_FUNCS)
    local_dict.update(ALLOWED_CONSTS)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in local_dict:
            local_dict[node.id] = sp.Symbol(node.id)
    return parse_expr(s, local_dict=local_dict, global_dict={})

def _pick_var(expr, v_flag: Optional[str]):
    if v_flag:
        return sp.Symbol(v_flag)
    syms = sorted(expr.free_symbols, key=lambda x: x.name)
    if not syms:
        return sp.Symbol("x")
    for s in syms:
        if s.name == "x":
            return s
    if len(syms) == 1:
        return syms[0]
    raise ValueError(f"E-MATH: ambiguous variable ({[s.name for s in syms]}); use -v=name")

def _parse_eq(raw: str):
    # Split on a single '=' (not ==, <=, >=, !=)
    parts = re.split(r"(?<![=!<>])=(?!=)", raw)
    if len(parts) == 2:
        return sp.Eq(safe_parse(parts[0]), safe_parse(parts[1]))
    if len(parts) == 1:
        return safe_parse(parts[0])
    raise ValueError(f"E-MATH: invalid equation '{raw}'")

def handle_math(ast_order: dict, root: Path, session=None) -> str:
    name = ast_order["name"]
    args = ast_order["args"]
    sfx = ast_order["suffix"]
    flags = ast_order["flags"]
    is_dry = bool(flags.get("dry"))
    v_flag = flags.get("v")

    if is_dry:
        return f"[DRY] {name}{sfx} args={args} flags={flags}"

    if name == "Math":
        expr = safe_parse(args[0][0])
        simp = sp.simplify(expr)
        var = _pick_var(expr, v_flag)
        deriv = sp.diff(expr, var)
        res = deriv
        out = f"Expression : {expr}\nSimplified : {simp}\nDerivative (wrt {var}): {deriv}"
    elif name == "Simp":
        expr = safe_parse(args[0][0])
        if sfx == "e":
            res = sp.expand(expr)
        elif sfx == "f":
            res = sp.factor(expr)
        elif sfx == "t":
            res = sp.trigsimp(expr)
        else:
            res = sp.simplify(expr)
        out = str(res)
    elif name == "Diff":
        expr = safe_parse(args[0][0])
        var = _pick_var(expr, v_flag)
        n = int(sfx) if sfx else 1
        res = sp.diff(expr, var, n)
        out = str(res)
    elif name == "Int":
        expr = safe_parse(args[0][0])
        var = _pick_var(expr, v_flag)
        if len(args) == 2:
            a_s, b_s = [x.strip() for x in args[1][0].split(",", 1)]
            res = sp.integrate(expr, (var, safe_parse(a_s), safe_parse(b_s)))
        else:
            res = sp.integrate(expr, var)
        out = str(res)
    elif name == "Solve":
        eqs = [_parse_eq(e) for e in args[0]]
        if len(args) == 2:
            vars_ = [sp.Symbol(v.strip()) for v in args[1][0].split(",")]
        else:
            free = set()
            for eq in eqs:
                free.update(eq.free_symbols)
            vars_ = sorted(free, key=lambda x: x.name)
        res = sp.solve(eqs[0] if len(eqs) == 1 else eqs, vars_ if len(vars_) > 1 else vars_[0])
        out = str(res)
    elif name == "Num":
        expr = safe_parse(args[0][0])
        n = int(sfx) if sfx else 10
        res = sp.N(expr, n)
        out = str(res)
    elif name == "Lap":
        expr = safe_parse(args[0][0])
        t, s = sp.symbols("t s")
        if sfx == "i":
            res = sp.inverse_laplace_transform(expr, s, t)
        else:
            res = sp.laplace_transform(expr, t, s, noconds=True)
        out = str(res)
    else:
        raise ValueError(f"E-MATH: unknown math order '{name}'")

    tex = sp.latex(res)
    if flags.get("tex"):
        out += f"\nlatex: {tex}"
    if "as" in flags:
        math_dir = root / "math"
        math_dir.mkdir(parents=True, exist_ok=True)
        p = math_dir / f"{flags['as']}.tex"
        p.write_text(tex + "\n", encoding="utf-8")
        out += f"\n[SAVED] {p}"
    if flags.get("doc") and session is not None and session.doc is not None:
        session.doc.body.append(f"\\begin{{equation}}\n{tex}\n\\end{{equation}}")
        out += "\n[DOC] appended Eq to open LaTeX buffer"
    return out
