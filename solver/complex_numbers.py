import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_complex(query: str) -> dict:
    expr = safe_parse(query.replace('i', 'I'))
    return {
        "answer": to_latex(expr.doit() if hasattr(expr, 'doit') else expr),
        "steps": [{"title": "Concept", "description": "Complex arithmetic.", "math": to_latex(expr)}]
    }
