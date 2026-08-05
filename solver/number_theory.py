import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_number_theory(query: str) -> dict:
    expr = safe_parse(query)
    
    steps = [
        {
            "title": "Concept Used",
            "description": "Number theory operations (e.g., primes, GCD, LCM, factors).",
            "math": to_latex(expr)
        }
    ]
    
    result = expr
    if hasattr(expr, 'doit'):
        result = expr.doit()
        
    return {
        "answer": to_latex(result),
        "steps": steps
    }
