import sys
import os

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from services.parser_service import parse_and_solve

test_queries = [
    # Arithmetic
    "2+5", "3-8", "10*5", "100/4", "3^4", "sqrt(16)", "√25", "cbrt(27)", "abs(-5)", "2(3+4)", 
    "5(2-7)+3", "10/(2+3)", "(5+5)(2+2)", "2^3 + 3^2", "factorial(4)", "10 % 3", "Mod(10, 3)", "pi", "e",
    
    # Algebra
    "3x", "2x+5", "5(x+1)", "(x+2)(x-3)", "x^2", "x²", "x^3 - 2x + 1", "2x = 10", "x^2 - 9 = 0", "3x + 2y",
    "x/2 + x/3", "factor(x^2 - 4)", "expand((x+2)^2)", "solve(x^2 - 5x + 6 = 0)", "solve(2x + 3 = 7)", "x*y*z", "2x(3x + 4)", "x(y+z)", "(x+y)^3", "x^2 + 2x + 1",
    
    # Calculus
    "integrate(x)", "integrate(x^2)", "integrate(sin(x))", "integrate(e^x)", "integrate(1/x)",
    "integrate((3x+2)/(x^2+2x+5))", "integrate(x*e^x)", "diff(x)", "diff(x^2)", "diff(sin(x))",
    "diff(e^x)", "diff(ln(x))", "diff(x^3 - 3x)", "limit(sin(x)/x, x, 0)", "limit(1/x, x, oo)",
    "limit((x^2-1)/(x-1), x, 1)", "Derivative(x^2, x)", "Integral(x, x)", "diff(tan(x))", "integrate(cos(x))",
    
    # Trigonometry
    "sin(x)", "cos(x)", "tan(x)", "sec(x)", "csc(x)", "cot(x)", "sin²(x)", "cos²(x)", "tan²(x)",
    "sin(x)^2", "cos(x)^2", "sin(pi/2)", "cos(pi)", "tan(pi/4)", "asin(x)", "acos(x)", "atan(x)",
    "sin(2x)", "cos(2x)", "tan(x/2)",
    
    # Matrices
    "Matrix([[1,2],[3,4]])", "Matrix([1, 2, 3])",
    
    # Statistics
    "mean([1, 2, 3, 4, 5])", "median([1, 2, 3, 4, 5])", "variance([1, 2, 3, 4, 5])", "std([1, 2, 3, 4, 5])",
    
    # Number Theory
    "gcd(14, 21)", "lcm(4, 6)", "isprime(17)", "factorint(100)", "gcd(100, 25)", "lcm(15, 20)",
    "isprime(15)", "factorint(56)",
    
    # Miscellaneous / Complex
    "3i", "2+5i", "(2+3i)*(1-4i)", "log(x)", "ln(x)", "log(100, 10)", "e^x", "e^(2x)"
]

passed = 0
failed = []

for q in test_queries:
    try:
        res, cat = parse_and_solve(q)
        passed += 1
    except Exception as e:
        failed.append((q, str(e)))

print(f"Passed: {passed}/{len(test_queries)}")
if failed:
    print("Failed queries:")
    for f in failed:
        print(f)
