import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_trigonometry(query: str) -> dict:
    expr = safe_parse(query)
    simplified = sp.trigsimp(expr)
    
    steps = [
        {
            "title": "Concept Used",
            "description": "Trigonometric identities and simplification.",
            "math": to_latex(expr)
        },
        {
            "title": "Trigonometric Simplification",
            "description": "Apply trigonometric identities (e.g., Pythagorean, double angle) to simplify the expression.",
            "math": f"{to_latex(expr)} = {to_latex(simplified)}"
        }
    ]
    
    return {
        "answer": to_latex(simplified),
        "steps": steps
    }
