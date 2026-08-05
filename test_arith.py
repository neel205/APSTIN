import sympy as sp
from sympy.parsing.sympy_parser import parse_expr

expr = parse_expr("125 + 39", evaluate=False)

print(f"Type: {type(expr)}")
print(f"Args: {expr.args}")

if isinstance(expr, sp.Add):
    for arg in expr.args:
        print(type(arg), arg)
