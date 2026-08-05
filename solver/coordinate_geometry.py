import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_coordinate(query: str) -> dict:
    expr = safe_parse(query)
    return {
        "answer": to_latex(expr),
        "steps": [{"title": "Concept", "description": "Coordinate Geometry.", "math": to_latex(expr)}]
    }
