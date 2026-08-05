import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_finance(query: str) -> dict:
    expr = safe_parse(query)
    return {
        "answer": to_latex(expr),
        "steps": [{"title": "Concept", "description": "Financial Mathematics.", "math": to_latex(expr)}]
    }
