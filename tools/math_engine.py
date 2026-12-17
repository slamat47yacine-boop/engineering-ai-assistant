import sympy as sp

def solve_expression(expr_str: str):
    x, t, s = sp.symbols('x t s')
    expr = sp.sympify(expr_str)
    print("Expression :", expr)
    print("Simplified :", sp.simplify(expr))
    print("Derivative (wrt x):", sp.diff(expr, x))

if __name__ == "__main__":
    print("=== Math Engine Ready ===")
    solve_expression("x**2 + 2*x + 1")
