from sympy.parsing.sympy_parser import parse_expr
import sympy as sp

local_dict = {'integrate': sp.Integral, 'diff': sp.Derivative}
expr = parse_expr('integrate(x^2)', local_dict=local_dict, evaluate=False)
print(type(expr))

expr2 = parse_expr('diff(x^2)', local_dict=local_dict, evaluate=False)
print(type(expr2))
