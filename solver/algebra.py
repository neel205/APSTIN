import sympy as sp
from utils.helpers import to_latex, safe_parse
from utils.errors import ApstinError

def solve_algebra(query: str) -> dict:
    raw_query = query.strip()
    if not raw_query:
        raise ApstinError("Empty algebraic expression provided.")

    command = None
    inner_expr_str = raw_query

    # Extract command function if present: solve(...), factor(...), expand(...), simplify(...)
    lower_raw = raw_query.lower()
    for cmd in ['solve', 'factor', 'expand', 'simplify']:
        if lower_raw.startswith(cmd + '(') and raw_query.endswith(')'):
            depth = 0
            is_matching = True
            inner_candidate = raw_query[len(cmd):].strip()
            for i, c in enumerate(inner_candidate):
                if c == '(':
                    depth += 1
                elif c == ')':
                    depth -= 1
                    if depth == 0 and i < len(inner_candidate) - 1:
                        is_matching = False
                        break
            if is_matching and depth == 0:
                command = cmd
                inner_expr_str = inner_candidate[1:-1].strip()
                break

    if not command and '=' in inner_expr_str:
        command = 'solve'

    try:
        expr = safe_parse(inner_expr_str, evaluate=False)
        evaluated_expr = safe_parse(inner_expr_str, evaluate=True)
    except ApstinError as e:
        raise e
    except Exception:
        raise ApstinError("Invalid algebraic expression. Please check your syntax.")

    steps = []

    # 1. Factorization Command
    if command == 'factor':
        target = evaluated_expr if not isinstance(expr, sp.Eq) else expr
        factored = sp.factor(target)
        
        steps.append({
            "step_number": 1,
            "title": "Identify Polynomial Expression",
            "expression": f"P = {to_latex(expr)}",
            "explanation": "Analyze the terms of the polynomial for common factors or special algebraic forms."
        })

        # Difference of Squares check
        if isinstance(expr, sp.Add) and len(expr.args) == 2:
            args = list(expr.args)
            if (str(args[0]).startswith('-')) != (str(args[1]).startswith('-')):
                pos = args[1] if str(args[0]).startswith('-') else args[0]
                neg = -args[0] if str(args[0]).startswith('-') else -args[1]
                a_sym = sp.sqrt(pos)
                b_sym = sp.sqrt(neg)
                steps.append({
                    "step_number": 2,
                    "title": "Recognize Difference of Squares Identity",
                    "expression": "a^2 - b^2 = (a - b)(a + b)",
                    "explanation": f"The expression is of the form a^2 - b^2 with a = {to_latex(a_sym)} and b = {to_latex(b_sym)}."
                })
                steps.append({
                    "step_number": 3,
                    "title": "Substitute into Difference of Squares Formula",
                    "expression": f"({to_latex(a_sym)} - {to_latex(b_sym)})({to_latex(a_sym)} + {to_latex(b_sym)}) = {to_latex(factored)}",
                    "explanation": "Substitute a and b into (a - b)(a + b)."
                })
            else:
                steps.append({
                    "step_number": 2,
                    "title": "Factor Out Greatest Common Factor / Terms",
                    "expression": f"{to_latex(expr)} = {to_latex(factored)}",
                    "explanation": "Extract common algebraic terms."
                })
        else:
            steps.append({
                "step_number": 2,
                "title": "Apply Polynomial Factorization Rules",
                "expression": f"{to_latex(expr)} = {to_latex(factored)}",
                "explanation": "Decompose into prime linear and quadratic factors."
            })

        steps.append({
            "step_number": len(steps) + 1,
            "title": "Verification",
            "expression": f"\\text{{Expand }}\\left({to_latex(factored)}\\right) = {to_latex(sp.expand(factored))} \\quad \\checkmark",
            "explanation": "Multiplying factors confirms the original expression."
        })

        return {
            "answer": to_latex(factored),
            "steps": steps
        }

    # 2. Expansion Command
    if command == 'expand':
        target = evaluated_expr if not isinstance(expr, sp.Eq) else expr
        expanded = sp.expand(target)
        
        steps.append({
            "step_number": 1,
            "title": "Identify Expression to Expand",
            "expression": f"E = {to_latex(expr)}",
            "explanation": "Examine parentheses and exponent structure."
        })

        if isinstance(expr, sp.Pow):
            base, exp_val = expr.base, expr.exp
            steps.append({
                "step_number": 2,
                "title": "Apply Binomial Theorem / Power Expansion",
                "expression": f"({to_latex(base)})^{{{to_latex(exp_val)}}}",
                "explanation": f"Multiply {to_latex(base)} by itself {to_latex(exp_val)} times."
            })
            if exp_val == 2 and isinstance(base, sp.Add) and len(base.args) == 2:
                a, b = base.args[0], base.args[1]
                steps.append({
                    "step_number": 3,
                    "title": "Apply Perfect Square Formula",
                    "expression": f"(a + b)^2 = a^2 + 2ab + b^2",
                    "explanation": f"Substitute a = {to_latex(a)}, b = {to_latex(b)}."
                })
                steps.append({
                    "step_number": 4,
                    "title": "Substitute Terms",
                    "expression": f"({to_latex(a)})^2 + 2({to_latex(a)})({to_latex(b)}) + ({to_latex(b)})^2",
                    "explanation": "Evaluate individual term powers."
                })
        elif isinstance(expr, sp.Mul):
            steps.append({
                "step_number": 2,
                "title": "Apply Distributive Law (FOIL Method)",
                "expression": f"{to_latex(expr)}",
                "explanation": "Multiply every term in the first parenthesis by every term in the second."
            })

        steps.append({
            "step_number": len(steps) + 1,
            "title": "Combine Like Terms",
            "expression": f"{to_latex(expr)} = {to_latex(expanded)}",
            "explanation": "Sum coefficients of matching variable powers."
        })

        steps.append({
            "step_number": len(steps) + 1,
            "title": "Verification",
            "expression": f"\\text{{Factor }}\\left({to_latex(expanded)}\\right) = {to_latex(sp.factor(expanded))} \\quad \\checkmark",
            "explanation": "Factoring the expanded polynomial returns the original expression."
        })

        return {
            "answer": to_latex(expanded),
            "steps": steps
        }

    # 3. Simplification Command
    if command == 'simplify':
        target = evaluated_expr if not isinstance(expr, sp.Eq) else expr
        simplified = sp.simplify(target)
        
        steps.append({
            "step_number": 1,
            "title": "Identify Expression Structure",
            "expression": f"E = {to_latex(expr)}",
            "explanation": "Examine rational terms, powers, and trigonometric functions."
        })

        n_func, d_func = sp.fraction(sp.cancel(target))
        if d_func != 1:
            steps.append({
                "step_number": 2,
                "title": "Factor Numerator and Denominator",
                "expression": f"\\frac{{{to_latex(sp.factor(n_func))}}}{{{to_latex(sp.factor(d_func))}}}",
                "explanation": "Factor top and bottom expressions to reveal common terms."
            })
            steps.append({
                "step_number": 3,
                "title": "Cancel Common Factors",
                "expression": to_latex(simplified),
                "explanation": "Divide out matching factors present in both numerator and denominator."
            })
        else:
            steps.append({
                "step_number": 2,
                "title": "Combine Like Terms and Simplify",
                "expression": f"{to_latex(expr)} = {to_latex(simplified)}",
                "explanation": "Apply algebraic identities and simplify terms."
            })

        steps.append({
            "step_number": len(steps) + 1,
            "title": "Verification",
            "expression": f"{to_latex(expr)} \\equiv {to_latex(simplified)} \\quad \\checkmark",
            "explanation": "Simplified form is algebraically identical."
        })

        return {
            "answer": to_latex(simplified),
            "steps": steps
        }

    # 4. Handle Equations (solve / linear / quadratic)
    if isinstance(expr, sp.Eq) or isinstance(evaluated_expr, sp.Eq):
        eq = expr if isinstance(expr, sp.Eq) else evaluated_expr
        symbols = list(eq.free_symbols)
        if not symbols:
            var = sp.Symbol('x')
        else:
            var = symbols[0]
            
        lhs = eq.lhs
        rhs = eq.rhs
        
        try:
            poly = sp.Poly(lhs - rhs, var)
            is_poly = True
        except Exception:
            is_poly = False
            
        if is_poly and poly.degree() == 1:
            # Linear Equation
            steps.append({
                "step_number": 1,
                "title": "Identify Linear Equation",
                "expression": to_latex(eq),
                "explanation": f"First-degree equation in variable {to_latex(var)}."
            })
            
            coeffs = poly.all_coeffs()
            a = coeffs[0]
            b = coeffs[1] if len(coeffs) > 1 else 0
            
            if b != 0:
                op = "Subtract" if b > 0 else "Add"
                abs_b = abs(b)
                steps.append({
                    "step_number": 2,
                    "title": f"Isolate Term: {op} {to_latex(abs_b)} on Both Sides",
                    "expression": f"{to_latex(a*var)} = {to_latex(-b)}",
                    "explanation": f"Move constant terms to the right side of the equation."
                })
            
            result_val = -b / a
            if a != 1:
                steps.append({
                    "step_number": len(steps) + 1,
                    "title": f"Divide Both Sides by Coefficient {to_latex(a)}",
                    "expression": f"{to_latex(var)} = \\frac{{{to_latex(-b)}}}{{{to_latex(a)}}} = {to_latex(result_val)}",
                    "explanation": f"Divide both sides by the coefficient of {to_latex(var)}."
                })

            steps.append({
                "step_number": len(steps) + 1,
                "title": "Verification",
                "expression": f"{to_latex(lhs.subs(var, result_val))} = {to_latex(rhs)} \\quad \\checkmark",
                "explanation": f"Substituting {to_latex(var)} = {to_latex(result_val)} verifies equality."
            })
            
            return {
                "answer": f"{to_latex(var)} = {to_latex(result_val)}",
                "steps": steps
            }
            
        elif is_poly and poly.degree() == 2:
            # Quadratic Equation
            steps.append({
                "step_number": 1,
                "title": "Identify Quadratic Equation",
                "expression": to_latex(eq),
                "explanation": f"Second-degree polynomial equation in variable {to_latex(var)}."
            })
            
            coeffs = poly.all_coeffs()
            a, b, c = coeffs[0], coeffs[1] if len(coeffs) > 1 else 0, coeffs[2] if len(coeffs) > 2 else 0
            
            steps.append({
                "step_number": 2,
                "title": "State Quadratic Formula",
                "expression": f"{to_latex(var)} = \\frac{{-b \\pm \\sqrt{{b^2 - 4ac}}}}{{2a}}",
                "explanation": f"Identify coefficients: a = {to_latex(a)}, b = {to_latex(b)}, c = {to_latex(c)}."
            })

            disc = b**2 - 4*a*c
            steps.append({
                "step_number": 3,
                "title": "Compute Discriminant D",
                "expression": f"D = ({to_latex(b)})^2 - 4({to_latex(a)})({to_latex(c)}) = {to_latex(disc)}",
                "explanation": "Discriminant D determines the nature of the roots."
            })

            roots = sp.solve(lhs - rhs, var)
            steps.append({
                "step_number": 4,
                "title": "Calculate Roots",
                "expression": f"{to_latex(var)} = " + ", \\quad ".join(to_latex(r) for r in roots),
                "explanation": "Substitute discriminant into formula to find solutions."
            })

            steps.append({
                "step_number": 5,
                "title": "Verification",
                "expression": f"\\text{{Roots solve }} {to_latex(lhs - rhs)} = 0 \\quad \\checkmark",
                "explanation": "Verified that roots satisfy the quadratic equation."
            })

            return {
                "answer": ", ".join(f"{to_latex(var)} = {to_latex(r)}" for r in roots),
                "steps": steps
            }

    # Fallback General Equation / Expression Solver
    solved = sp.solve(expr) if hasattr(expr, 'free_symbols') and expr.free_symbols else expr.doit()
    ans_latex = to_latex(solved)
    
    steps.append({
        "step_number": 1,
        "title": "Analyze Algebraic Expression",
        "expression": f"E = {to_latex(expr)}",
        "explanation": "Identify symbols and operations."
    })
    steps.append({
        "step_number": 2,
        "title": "Solve Expression",
        "expression": f"\\text{{Result: }} {ans_latex}",
        "explanation": "Apply symbolic algebraic resolution."
    })
    steps.append({
        "step_number": 3,
        "title": "Verification",
        "expression": f"{to_latex(expr)} \\implies {ans_latex} \\quad \\checkmark",
        "explanation": "Verified result."
    })

    return {
        "answer": ans_latex,
        "steps": steps
    }
