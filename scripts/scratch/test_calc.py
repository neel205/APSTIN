import json
import sys
sys.stdout.reconfigure(encoding='utf-8')
from solver.calculus import solve_calculus

queries = [
    # U-Sub
    "integrate((2*x+1)^7)",
    # Rational
    "integrate((2*x)/(x^2+1))",
    "integrate((5*x)/(x^2+9))",
    # Partial Fractions
    "integrate(1/(x^2-1))",
    # Integration by Parts
    "integrate(x^2*exp(x))",
    # Powers and roots
    "integrate(sqrt(x))",
    # Trig Identities
    "integrate(sin(x)^2)",
    # Fallback
    "integrate((3*x+2)/(x^2+2*x+5))"
]

for q in queries:
    print(f"\n--- {q} ---")
    try:
        res = solve_calculus(q)
        for s in res['steps']:
            print(f"Step {s['step_number']}: {s['title']}")
            print(f"  Expr: {s['expression']}")
            print(f"  Expl: {s['explanation']}")
    except Exception as e:
        print(f"ERROR: {e}")
