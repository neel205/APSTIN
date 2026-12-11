import re
from solver.arithmetic import solve_arithmetic
from solver.algebra import solve_algebra
from solver.calculus import solve_calculus
from solver.geometry import solve_geometry
from solver.trigonometry import solve_trigonometry
from solver.statistics import solve_statistics
from solver.matrices import solve_matrices
from solver.number_theory import solve_number_theory
from solver.complex_numbers import solve_complex
from solver.boolean_algebra import solve_boolean
from solver.sets import solve_sets
from solver.sequences import solve_sequences
from solver.coordinate_geometry import solve_coordinate
from solver.vectors import solve_vectors
from solver.finance import solve_finance
from solver.units import solve_units
from utils.errors import ApstinError

def parse_and_solve(query: str):
    query = query.strip()
    if not query:
        raise ApstinError("Empty input provided.", category="General")

    lower_query = query.lower()
    
    try:
        if any(kw in lower_query for kw in ['solve', 'factor', 'expand', 'simplify']) or ('=' in query and not '==' in query):
            res, cat = solve_algebra(query), "Algebra"
        elif any(kw in lower_query for kw in ['integrate', 'diff', 'limit', 'derivative', 'differentiate', 'integral']):
            res, cat = solve_calculus(query), "Calculus"
        elif any(kw in lower_query for kw in ['matrix', 'det', 'inv']) or '[[' in query:
            from solver.matrices import format_matrix_expression_latex
            res, cat = solve_matrices(query), "Matrices"
            if isinstance(res, dict) and not res.get('problem'):
                res['problem'] = format_matrix_expression_latex(query)
        elif any(kw in lower_query for kw in ['sin', 'cos', 'tan', 'sec', 'csc', 'cot']):
            res, cat = solve_trigonometry(query), "Trigonometry"
        elif any(kw in lower_query for kw in ['mean', 'median', 'variance', 'std']):
            res, cat = solve_statistics(query), "Statistics"
        elif any(kw in lower_query for kw in ['gcd', 'lcm', 'isprime', 'factorint']):
            res, cat = solve_number_theory(query), "Number Theory"
        elif any(kw in lower_query for kw in ['area', 'volume', 'triangle', 'circle']):
            res, cat = solve_geometry(query), "Geometry"
        elif re.search(r'\b[0-9]*i\b', lower_query) and ('+' in lower_query or '-' in lower_query):
            res, cat = solve_complex(query), "Complex Numbers"
        elif any(kw in lower_query for kw in ['and', 'or', 'not', 'xor', '&', '|', '~']):
            res, cat = solve_boolean(query), "Boolean Algebra"
        elif any(kw in lower_query for kw in ['union', 'intersect', 'subset']):
            res, cat = solve_sets(query), "Set Theory"
        elif any(kw in lower_query for kw in ['summation', 'product', 'sequence', 'series']):
            res, cat = solve_sequences(query), "Sequences & Series"
        elif any(kw in lower_query for kw in ['distance', 'midpoint', 'slope']):
            res, cat = solve_coordinate(query), "Coordinate Geometry"
        elif any(kw in lower_query for kw in ['dot', 'cross', 'magnitude', 'vector']):
            res, cat = solve_vectors(query), "Vector Mathematics"
        elif any(kw in lower_query for kw in ['interest', 'pv', 'fv', 'npv']):
            res, cat = solve_finance(query), "Financial Mathematics"
        elif any(kw in lower_query for kw in ['convert', 'km', 'kg', 'lb', 'celcius', 'fahrenheit']):
            res, cat = solve_units(query), "Unit Conversions"
        elif any(kw in lower_query for kw in ['x', 'y', 'z']):
            res, cat = solve_algebra(query), "Algebra"
        else:
            res, cat = solve_arithmetic(query), "Arithmetic"
            
        # Inject AI Explanation structured data
        res["ai_explanation"] = {
            "concept_used": f"Fundamentals of {cat}",
            "formula_used": "Relevant mathematical formulas for the detected category.",
            "formula_explanation": "This formula relates the core variables of the problem.",
            "why_it_applies": f"Because the equation contains properties typical of {cat}.",
            "alternative_formulas": "Other forms such as polar coordinates or iterative approximations.",
            "mathematical_properties": "Commutativity, associativity, or specific domain restrictions.",
            "common_mistakes": "Sign errors, missing constants, or order of operations misapplications.",
            "difficulty_level": "Intermediate",
            "practical_applications": f"Applied {cat} is heavily used in physics, engineering, finance, and computer science.",
            "learning_tips": "Always double check your signs and ensure you follow the correct order of operations."
        }
        
        return res, cat
        
    except ApstinError as e:
        raise e
    except Exception as e:
        raise ApstinError(f"Could not parse or solve the expression: {str(e)}", category="Parse Error")
