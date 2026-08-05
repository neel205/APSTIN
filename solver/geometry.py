import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_geometry(query: str) -> dict:
    expr = safe_parse(query)
    steps = [
        {
            "title": "Concept Used",
            "description": "Geometric properties and calculations.",
            "math": to_latex(expr)
        }
    ]
    
    return {
        "answer": to_latex(expr),
        "steps": steps
    }
