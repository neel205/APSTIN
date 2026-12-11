import sympy as sp
import re
from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
    convert_xor,
    function_exponentiation,
    implicit_application
)
from utils.errors import ApstinError

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

def is_valid_email(email: str) -> bool:
    """Validate email address format strictly."""
    if not email or not isinstance(email, str):
        return False
    email_clean = email.strip()
    if len(email_clean) > 254:
        return False
    return bool(EMAIL_REGEX.match(email_clean))


def safe_parse(query: str, evaluate: bool = False):
    """Safely parse user mathematical input using advanced transformations."""
    try:
        # Prevent completely empty queries
        if not query or not query.strip():
            raise ValueError("Empty query")
            
        # Convert common mathematical notation
        query = query.replace('√', 'sqrt')
        query = query.replace('ln', 'log')
        query = query.replace('π', 'pi')
        query = query.replace('²', '**2')
        query = query.replace('³', '**3')
        
        # Replace function aliases
        query = re.sub(r'\bdifferentiate\(', 'diff(', query, flags=re.IGNORECASE)
        query = re.sub(r'\bderivative\(', 'diff(', query, flags=re.IGNORECASE)
        query = re.sub(r'\bintegral\(', 'integrate(', query, flags=re.IGNORECASE)

        # Replace standalone 'e' with 'E' for sympy to recognize Euler's number
        # Be careful not to replace 'e' inside words like 'integrate' or 'sec'
        query = re.sub(r'\be\b', 'E', query)
        
        transformations = standard_transformations + (
            implicit_multiplication_application,
            convert_xor,
            function_exponentiation,
            implicit_application
        )
        
        def __my_integrate(func_expr, *args):
            if not args:
                syms = list(func_expr.free_symbols)
                args = (syms[0],) if syms else (sp.Symbol('x'),)
            return sp.Integral(func_expr, *args)
            
        def __my_diff(func_expr, *args):
            if not args:
                syms = list(func_expr.free_symbols)
                args = (syms[0],) if syms else (sp.Symbol('x'),)
            return sp.Derivative(func_expr, *args)
            
        local_dict = {}
        if not evaluate:
            local_dict['integrate'] = __my_integrate
            local_dict['integral'] = __my_integrate
            local_dict['diff'] = __my_diff
            local_dict['differentiate'] = __my_diff
            local_dict['derivative'] = __my_diff
            
        # Handle equations explicitly
        if '=' in query and 'Eq(' not in query and 'limit' not in query:
            parts = query.split('=')
            if len(parts) == 2:
                lhs = parse_expr(parts[0].strip(), local_dict=local_dict, transformations=transformations, evaluate=evaluate)
                rhs = parse_expr(parts[1].strip(), local_dict=local_dict, transformations=transformations, evaluate=evaluate)
                return sp.Eq(lhs, rhs)
                
        return parse_expr(query, local_dict=local_dict, transformations=transformations, evaluate=evaluate)
    except Exception as e:
        raise ApstinError("The expression could not be interpreted. Please check the syntax or try using a supported mathematical format.", category="Parse Error")

def to_latex(expr):
    """Safely convert a SymPy expression to a LaTeX string."""
    try:
        return sp.latex(expr)
    except Exception:
        return str(expr)
