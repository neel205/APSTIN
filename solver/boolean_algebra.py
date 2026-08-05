import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_boolean(query: str) -> dict:
    # Basic sympify
    expr = safe_parse(query)
    return {
        "answer": to_latex(sp.simplify_logic(expr) if hasattr(sp, 'simplify_logic') else expr),
        "steps": [{"title": "Concept", "description": "Boolean algebra simplification.", "math": to_latex(expr)}]
    }
