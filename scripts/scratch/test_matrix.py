import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor

def get_expr(query):
    transformations = standard_transformations + (implicit_multiplication_application, convert_xor)
    # Add 'Matrix' to local_dict so parse_expr knows what it is
    local_dict = {'Matrix': sp.Matrix}
    return parse_expr(query, local_dict=local_dict, transformations=transformations, evaluate=False)

query = "Matrix([[1,2],[3,4]]) + Matrix([[2,3],[3,4]])"
expr = get_expr(query)

print(f"Type: {type(expr)}")
print(f"Args: {expr.args}")

if isinstance(expr, sp.Add):
    for arg in expr.args:
        print(type(arg), arg)
