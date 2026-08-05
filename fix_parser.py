import os
import glob

helpers_code = """import sympy as sp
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

def safe_parse(query: str):
    \"\"\"Safely parse user mathematical input using advanced transformations.\"\"\"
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
        
        # Replace standalone 'e' with 'E' for sympy to recognize Euler's number
        # Be careful not to replace 'e' inside words like 'integrate' or 'sec'
        query = re.sub(r'\\be\\b', 'E', query)
        
        transformations = standard_transformations + (
            implicit_multiplication_application,
            convert_xor,
            function_exponentiation,
            implicit_application
        )
        
        # Handle equations explicitly
        if '=' in query and 'Eq(' not in query and 'limit' not in query:
            parts = query.split('=')
            if len(parts) == 2:
                lhs = parse_expr(parts[0].strip(), transformations=transformations, evaluate=False)
                rhs = parse_expr(parts[1].strip(), transformations=transformations, evaluate=False)
                return sp.Eq(lhs, rhs)
                
        return parse_expr(query, transformations=transformations, evaluate=False)
    except Exception as e:
        raise ApstinError("The expression could not be interpreted. Please check the syntax or try using a supported mathematical format.", category="Parse Error")

def to_latex(expr):
    \"\"\"Safely convert a SymPy expression to a LaTeX string.\"\"\"
    try:
        return sp.latex(expr)
    except Exception:
        return str(expr)
"""

with open('utils/helpers.py', 'w', encoding='utf-8') as f:
    f.write(helpers_code)

solver_files = glob.glob('solver/*.py')
for fpath in solver_files:
    if '__init__' in fpath: continue
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'sp.sympify' in content:
        if 'from utils.helpers import to_latex' in content:
            content = content.replace('from utils.helpers import to_latex', 'from utils.helpers import to_latex, safe_parse')
        else:
            content = "from utils.helpers import safe_parse\n" + content
            
        content = content.replace('sp.sympify(query)', 'safe_parse(query)')
        content = content.replace("sp.sympify(query.replace('i', 'I'))", "safe_parse(query.replace('i', 'I'))")
        
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(content)

graph_fpath = 'services/graph_service.py'
with open(graph_fpath, 'r', encoding='utf-8') as f:
    graph_content = f.read()

if 'sp.sympify' in graph_content:
    if 'from utils.helpers import safe_parse' not in graph_content:
        graph_content = "from utils.helpers import safe_parse\n" + graph_content
    graph_content = graph_content.replace('sp.sympify(query)', 'safe_parse(query)')
    with open(graph_fpath, 'w', encoding='utf-8') as f:
        f.write(graph_content)

print("Parser updated successfully in all files.")
