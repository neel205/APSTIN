import sympy as sp
from sympy.parsing.sympy_parser import parse_expr, standard_transformations, implicit_multiplication_application, convert_xor

def get_expr(query):
    transformations = standard_transformations + (implicit_multiplication_application, convert_xor)
    return parse_expr(query, transformations=transformations, evaluate=False)

def test_linear():
    print("Testing Linear Equation: 2x + 4 = 14")
    # Need to handle '=' explicitly because evaluate=False might not work well with parse_expr and '='
    query = "2*x + 4 = 14"
    if '=' in query:
        lhs, rhs = query.split('=')
        eq = sp.Eq(get_expr(lhs), get_expr(rhs), evaluate=False)
    else:
        eq = get_expr(query)
    
    print("Equation:", eq)
    if isinstance(eq, sp.Eq):
        lhs = eq.lhs
        rhs = eq.rhs
        # Isolate x
        var = list(eq.free_symbols)[0]
        # Get polynomial coefficients
        p = sp.Poly(lhs - rhs, var)
        if p.degree() == 1:
            coeffs = p.all_coeffs()
            a = coeffs[0]
            b = coeffs[1]
            print(f"Step 1: Subtract {b} from both sides -> {a*var} = {-b}")
            print(f"Step 2: Divide both sides by {a} -> {var} = {-b/a}")
            
def test_integration():
    print("\nTesting Integration: integrate(x**2)")
    # SymPy's integrate without evaluate
    x = sp.Symbol('x')
    expr = sp.Integral(x**2, x)
    print("Expression:", expr)
    integrand = expr.function
    var = expr.variables[0]
    if isinstance(integrand, sp.Pow) and integrand.base == var:
        n = integrand.exp
        print(f"Concept: Power Rule (x^n -> x^(n+1)/(n+1))")
        print(f"Step 1: n = {n}")
        print(f"Step 2: Increase exponent by 1 -> {n} + 1 = {n+1}")
        print(f"Step 3: Divide by {n+1} -> {var**(n+1)} / {n+1}")
        
if __name__ == "__main__":
    test_linear()
    test_integration()
