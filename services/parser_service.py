import re
from solver.arithmetic import solve_arithmetic
from solver.algebra import solve_algebra
from solver.calculus import solve_calculus
from solver.geometry import solve_geometry
from solver.trigonometry import solve_trigonometry
from solver.statistics import solve_statistics
from solver.matrices import solve_matrices, format_matrix_expression_latex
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

_SOLVER_MAP = {
    "Algebra": solve_algebra,
    "Arithmetic": solve_arithmetic,
    "Calculus": solve_calculus,
    "Matrices": solve_matrices,
    "Trigonometry": solve_trigonometry,
    "Statistics": solve_statistics,
    "Number Theory": solve_number_theory,
    "Geometry": solve_geometry,
    "Complex Numbers": solve_complex,
    "Boolean Algebra": solve_boolean,
    "Set Theory": solve_sets,
    "Sequences & Series": solve_sequences,
    "Coordinate Geometry": solve_coordinate,
    "Vector Mathematics": solve_vectors,
    "Financial Mathematics": solve_finance,
    "Unit Conversions": solve_units,
}

_TRIG_CALL_OR_WORD_RE = re.compile(r'\b(?:a?(?:sin|cos|tan|sec|csc|cot)h?)\b')
_TRIG_FN_RE = re.compile(r'\b(?:a?(?:sin|cos|tan|sec|csc|cot)h?\s*[²³]?|deg|rad)\s*\(')
_IMAG_UNIT_RE = re.compile(r'(?<![a-zA-Z0-9_])(?:\d+(?:\.\d+)?i|i)(?![a-zA-Z0-9_])')

_OUTER_FUNCTION_CATEGORIES = {
    # Calculus
    "integrate": "Calculus",
    "integral": "Calculus",
    "diff": "Calculus",
    "differentiate": "Calculus",
    "derivative": "Calculus",
    "limit": "Calculus",
    # Sequences & Series
    "sum": "Sequences & Series",
    "summation": "Sequences & Series",
    "product": "Sequences & Series",
    "sequence": "Sequences & Series",
    "series": "Sequences & Series",
    "taylor": "Sequences & Series",
    "maclaurin": "Sequences & Series",
    # Matrices
    "matrix": "Matrices",
    "det": "Matrices",
    "determinant": "Matrices",
    "inv": "Matrices",
    "inverse": "Matrices",
    "transpose": "Matrices",
    "rank": "Matrices",
    "adjoint": "Matrices",
    "trace": "Matrices",
    "eigenvals": "Matrices",
    "ludecomposition": "Matrices",
    "qrdecomposition": "Matrices",
    "rref": "Matrices",
    # Number Theory
    "factorint": "Number Theory",
    "isprime": "Number Theory",
    "prime": "Number Theory",
    "gcd": "Number Theory",
    "lcm": "Number Theory",
    "totient": "Number Theory",
    "divisors": "Number Theory",
    "mod": "Number Theory",
    "mod_inverse": "Number Theory",
    "modinv": "Number Theory",
    "inverse_mod": "Number Theory",
    # Statistics
    "mean": "Statistics",
    "average": "Statistics",
    "median": "Statistics",
    "mode": "Statistics",
    "variance": "Statistics",
    "std": "Statistics",
    "stdev": "Statistics",
    "ncr": "Statistics",
    "npr": "Statistics",
    # Coordinate Geometry
    "distance": "Coordinate Geometry",
    "midpoint": "Coordinate Geometry",
    "slope": "Coordinate Geometry",
    # Geometry
    "area": "Geometry",
    "volume": "Geometry",
    "perimeter": "Geometry",
    "circumference": "Geometry",
    "hypotenuse": "Geometry",
    # Financial Mathematics
    "simple_interest": "Financial Mathematics",
    "compound_interest": "Financial Mathematics",
    "interest": "Financial Mathematics",
    "pv": "Financial Mathematics",
    "fv": "Financial Mathematics",
    "npv": "Financial Mathematics",
    "emi": "Financial Mathematics",
    "cagr": "Financial Mathematics",
    "roi": "Financial Mathematics",
    # Set Theory
    "union": "Set Theory",
    "intersect": "Set Theory",
    "intersection": "Set Theory",
    "difference": "Set Theory",
    "symmetric_difference": "Set Theory",
    "subset": "Set Theory",
    "superset": "Set Theory",
    "cardinality": "Set Theory",
    # Unit Conversions
    "convert": "Unit Conversions",
    # Vector Mathematics
    "vector": "Vector Mathematics",
    "dot": "Vector Mathematics",
    "cross": "Vector Mathematics",
    "magnitude": "Vector Mathematics",
    "unit_vector": "Vector Mathematics",
    "norm": "Vector Mathematics",
    # Trigonometry
    "sin": "Trigonometry",
    "cos": "Trigonometry",
    "tan": "Trigonometry",
    "sec": "Trigonometry",
    "csc": "Trigonometry",
    "cot": "Trigonometry",
    "asin": "Trigonometry",
    "acos": "Trigonometry",
    "atan": "Trigonometry",
    "sinh": "Trigonometry",
    "cosh": "Trigonometry",
    "tanh": "Trigonometry",
    "deg": "Trigonometry",
    "rad": "Trigonometry",
    # Algebra
    "factor": "Algebra",
    "expand": "Algebra",
    "simplify": "Algebra",
}

_PATTERN_RULES = [
    ("Number Theory", re.compile(
        r'\b(?:mod_inverse|modinv|inverse_mod)\s*\(|\bmod\s+inverse\s*\('
    )),
    ("Matrices", re.compile(
        r'\[\[|\bmatrix\s*\(|\b(?:det|determinant|inv|inverse|transpose)\s*\(|(?:\)|\]|\bm\d+)\s*(?:\.t|\^t)\b'
    )),
    ("Calculus", re.compile(
        r'\b(?:integrate|integral|diff|differentiate|derivative|limit)\s*\(|\b(?:integrate|integral|differentiate|derivative|limit)\b'
    )),
    ("Sequences & Series", re.compile(
        r'\b(?:sum|summation|product|sequence|series|taylor|maclaurin)\s*\(|\b(?:summation|sequence|series)\b'
    )),
    ("Number Theory", re.compile(
        r'\b(?:factorint|isprime|prime|gcd|lcm|totient|divisors|mod_inverse|modinv|inverse_mod)\s*\(|\b(?:factorint|isprime|gcd|lcm)\b|\bmod\b'
    )),
    ("Statistics", re.compile(
        r'\b(?:mean|average|median|mode|variance|std|stdev|ncr|npr)\s*\(|\b(?:mean|median|variance|std)\b'
    )),
    ("Coordinate Geometry", re.compile(
        r'\b(?:distance|midpoint|slope)\s*\(|\b(?:distance|midpoint|slope)\b'
    )),
    ("Geometry", re.compile(
        r'\b(?:area|volume|perimeter|circumference|hypotenuse)\s*\(|\b(?:area|volume|triangle|circle|sphere|cylinder|cone|rectangle|square)\b'
    )),
    ("Financial Mathematics", re.compile(
        r'\b(?:simple_interest|compound_interest|interest|pv|fv|npv|emi|cagr|roi)\s*\(|\b(?:simple_interest|compound_interest|interest|pv|fv|npv)\b'
    )),
    ("Set Theory", re.compile(
        r'\b(?:union|intersect|intersection|difference|symmetric_difference|subset|superset|cardinality)\s*\(|\b(?:union|intersect|intersection|subset|superset)\b|[∪∩⊆⊇]'
    )),
    ("Unit Conversions", re.compile(
        r'\bconvert\s*\(|\bconvert\b|\b(?:km|kg|lb|lbs|celsius|celcius|fahrenheit|kelvin)\b'
    )),
    ("Vector Mathematics", re.compile(
        r'\b(?:vector|dot|cross|magnitude|unit_vector|norm)\s*\(|\b(?:vector|dot|cross|magnitude)\b'
    )),
    ("Trigonometry", re.compile(
        r'\b(?:a?(?:sin|cos|tan|sec|csc|cot)h?\s*[²³]?|deg|rad)\s*\(|\b(?:a?(?:sin|cos|tan|sec|csc|cot)h?)\b'
    )),
    ("Boolean Algebra", re.compile(
        r'\b(?:and|or|not|xor|nand|nor|true|false)\b|[&|~∨∧¬⊕]'
    )),
    ("Complex Numbers", re.compile(
        r'(?<![a-zA-Z_])[0-9]*i\b|\b(?:conjugate|arg)\s*\('
    )),
]

_ALGEBRA_VAR_OR_CMD_RE = re.compile(
    r'\b(?:solve|factor|expand|simplify)\b|(?<![a-zA-Z])[xyz](?![a-zA-Z])'
)


def _extract_outer_function(query: str):
    """Return (func_name_lower, inner_text) if query is a single outer function call."""
    m = re.match(r'^([a-zA-Z_][a-zA-Z0-9_]*)\s*\(', query)
    if not m or not query.endswith(')'):
        return None, None
    open_idx = m.end() - 1
    depth = 0
    for idx in range(open_idx, len(query)):
        ch = query[idx]
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0:
                if idx == len(query) - 1:
                    return m.group(1).lower(), query[open_idx + 1:-1].strip()
                return None, None
    return None, None


def detect_category(query: str) -> str:
    """Deterministically classify a mathematical query into an APSTIN solver category."""
    q = (query or "").strip()
    if not q:
        raise ApstinError("Empty input provided.", category="General")

    lq = q.lower()

    # 1. Outer wrapper function recognition (prevents inner calls from hijacking outer commands)
    outer_fn, inner_text = _extract_outer_function(lq)
    if outer_fn:
        if outer_fn == "solve":
            if _TRIG_FN_RE.search(inner_text or "") or _TRIG_CALL_OR_WORD_RE.search(inner_text or ""):
                return "Trigonometry"
            return "Algebra"
        if outer_fn in _OUTER_FUNCTION_CATEGORIES:
            return _OUTER_FUNCTION_CATEGORIES[outer_fn]

    # 2. Word-boundary & function-call pattern matching (ordered to handle compound queries)
    for category, pattern in _PATTERN_RULES:
        if pattern.search(lq):
            if category == "Trigonometry" and _IMAG_UNIT_RE.search(lq):
                return "Complex Numbers"
            return category

    # 3. Algebraic commands, equations (single '='), or standard variables (x, y, z)
    has_single_eq = ('=' in q and '==' not in q and '<=' not in q and '>=' not in q and '!=' not in q)
    if has_single_eq or _ALGEBRA_VAR_OR_CMD_RE.search(lq):
        return "Algebra"

    return "Arithmetic"


def parse_and_solve(query: str):
    query = (query or "").strip()
    if not query:
        raise ApstinError("Empty input provided.", category="General")

    cat = detect_category(query)
    solver_fn = _SOLVER_MAP[cat]

    try:
        res = solver_fn(query)
        if cat == "Matrices" and isinstance(res, dict) and not res.get('problem'):
            res['problem'] = format_matrix_expression_latex(query)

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
