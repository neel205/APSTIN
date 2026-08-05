import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_sequences(query: str) -> dict:
    expr = safe_parse(query)
    return {
        "answer": to_latex(expr.doit() if hasattr(expr, 'doit') else expr),
        "steps": [{"title": "Concept", "description": "Sequences and Series evaluation.", "math": to_latex(expr)}]
    }
