import sympy as sp
x = sp.Symbol('x')

def check_rational(expr):
    n, d = sp.fraction(sp.cancel(expr))
    if d != 1:
        # Check if n is a multiple of d's derivative
        d_diff = sp.diff(d, x)
        k = sp.simplify(n / d_diff)
        if not k.has(x):
            print(f"Logarithmic Integral! u = {d}, k = {k}")
            return True
            
        # Check partial fractions
        apart_expr = sp.apart(expr)
        if apart_expr != expr:
            print(f"Partial Fractions! {apart_expr}")
            return True
            
    return False

def check_usub(expr):
    # e.g., (2x+1)^7
    if isinstance(expr, sp.Pow):
        base, exp = expr.base, expr.exp
        if exp.is_constant() and base.has(x) and sp.diff(base, x).is_constant():
            print(f"Linear U-Sub! u = {base}")
            return True
    return False

check_rational((2*x) / (x**2 + 1))
check_rational((5*x) / (x**2 + 9))
check_rational(1 / (x**2 - 1))
check_usub((2*x + 1)**7)
