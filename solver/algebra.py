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
            # Verify outer matching parenthesis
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

    # If no explicit command but query contains '=', default command is 'solve'
    if not command and '=' in inner_expr_str:
        command = 'solve'

    try:
        expr = safe_parse(inner_expr_str, evaluate=False)
        evaluated_expr = safe_parse(inner_expr_str, evaluate=True)
    except ApstinError as e:
        raise e
    except Exception as e:
        raise ApstinError("Invalid algebraic expression. Please check your syntax.")

    steps = []
    step_num = 1

    # 1. Handle factor command
    if command == 'factor':
        target = evaluated_expr if not isinstance(expr, sp.Eq) else expr
        factored = sp.factor(target)
        steps.append({
            "step_number": 1,
            "title": "Concept Used",
            "expression": f"\\text{{Factorization of }} {to_latex(expr)}",
            "explanation": "Rewrite polynomial as a product of simpler factors."
        })
        steps.append({
            "step_number": 2,
            "title": "Factorize",
            "expression": f"{to_latex(expr)} = {to_latex(factored)}",
            "explanation": "Factor terms using common factors or algebraic identities."
        })
        return {
            "answer": to_latex(factored),
            "steps": steps
        }

    # 2. Handle expand command
    if command == 'expand':
        target = evaluated_expr if not isinstance(expr, sp.Eq) else expr
        expanded = sp.expand(target)
        steps.append({
            "step_number": 1,
            "title": "Concept Used",
            "expression": f"\\text{{Algebraic Expansion of }} {to_latex(expr)}",
            "explanation": "Apply distributive law and binomial expansion to expand terms."
        })
        steps.append({
            "step_number": 2,
            "title": "Expand",
            "expression": f"{to_latex(expr)} = {to_latex(expanded)}",
            "explanation": "Multiply out all parentheses and combine like terms."
        })
        return {
            "answer": to_latex(expanded),
            "steps": steps
        }

    # 3. Handle simplify command
    if command == 'simplify':
        target = evaluated_expr if not isinstance(expr, sp.Eq) else expr
        simplified = sp.simplify(target)
        steps.append({
            "step_number": 1,
            "title": "Concept Used",
            "expression": f"\\text{{Simplification of }} {to_latex(expr)}",
            "explanation": "Simplify expression to its lowest terms."
        })
        steps.append({
            "step_number": 2,
            "title": "Simplify Result",
            "expression": f"{to_latex(expr)} = {to_latex(simplified)}",
            "explanation": "Cancel common factors and combine like terms."
        })
        return {
            "answer": to_latex(simplified),
            "steps": steps
        }

    # 4. Handle Equations (either explicitly or command == 'solve' or contains sp.Eq)
    if isinstance(expr, sp.Eq) or isinstance(evaluated_expr, sp.Eq):
        eq = expr if isinstance(expr, sp.Eq) else evaluated_expr
        symbols = list(eq.free_symbols)
        if not symbols:
            result = eq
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
                    "step_number": step_num,
                    "title": "Concept",
                    "expression": to_latex(eq),
                    "explanation": "Linear Equation"
                })
                step_num += 1
                
                coeffs = poly.all_coeffs()
                a = coeffs[0]
                b = coeffs[1] if len(coeffs) > 1 else 0
                
                op = "Subtract" if b > 0 else "Add"
                abs_b = abs(b)
                if b != 0:
                    steps.append({
                        "step_number": step_num,
                        "title": f"{op} {to_latex(abs_b)} from both sides.",
                        "expression": f"{to_latex(a*var)} = {to_latex(-b)}",
                        "explanation": f"To isolate the variable {var}, remove the constant term from the left side."
                    })
                    step_num += 1
                
                result_val = -b / a
                if a != 1:
                    steps.append({
                        "step_number": step_num,
                        "title": f"Divide both sides by {to_latex(a)}.",
                        "expression": f"{to_latex(var)} = {to_latex(result_val)}",
                        "explanation": f"Divide both sides by the coefficient of {var}."
                    })
                    step_num += 1
                
                ver_lhs = lhs.subs(var, result_val)
                steps.append({
                    "step_number": step_num,
                    "title": "Verification",
                    "expression": f"{to_latex(ver_lhs)} = {to_latex(rhs)} \\; \\checkmark",
                    "explanation": "Substitute the value back into the original equation."
                })
                step_num += 1
                
                result = [result_val]
                
            elif is_poly and poly.degree() == 2:
                # Quadratic Equation
                steps.append({
                    "step_number": step_num,
                    "title": "Concept Used",
                    "expression": to_latex(eq),
                    "explanation": "Recognize the equation as quadratic."
                })
                step_num += 1
                
                factored = sp.factor(lhs - rhs)
                if isinstance(factored, sp.Mul):
                    steps.append({
                        "step_number": step_num,
                        "title": "Factorize.",
                        "expression": f"{to_latex(factored)} = 0",
                        "explanation": "Factor the quadratic expression."
                    })
                    step_num += 1
                    
                    roots = []
                    for arg in factored.args:
                        if var in arg.free_symbols:
                            sol = sp.solve(arg, var)
                            if sol:
                                roots.append(f"{to_latex(arg)} = 0 \\implies {to_latex(var)} = {to_latex(sol[0])}")
                            
                    if roots:
                        steps.append({
                            "step_number": step_num,
                            "title": "Apply the Zero Product Property.",
                            "expression": "\\quad ".join(roots),
                            "explanation": "Set each factor to zero to find the roots."
                        })
                        step_num += 1
                    
                result = sp.solve(eq, var)
                
                steps.append({
                    "step_number": step_num,
                    "title": "Verification",
                    "expression": "Substitute each value into the original equation.",
                    "explanation": "Verify roots."
                })
                step_num += 1
            else:
                # Generic equation fallback
                result = sp.solve(eq, var)
                steps.append({
                    "step_number": step_num,
                    "title": f"Solving for {to_latex(var)}",
                    "expression": f"{to_latex(var)} \\in \\{{{', '.join(to_latex(r) for r in result)}\\}}",
                    "explanation": "Isolate the variable using standard algebraic techniques."
                })
                step_num += 1

        if isinstance(result, list):
            ans = ", ".join([f"{to_latex(var)} = {to_latex(r)}" for r in result])
        else:
            ans = to_latex(result)

        return {
            "answer": ans,
            "steps": steps
        }

    # 5. Expression Simplification Fallback
    result = sp.simplify(evaluated_expr)
    if result != expr:
        steps.append({
            "step_number": step_num,
            "title": "Simplification",
            "expression": to_latex(result),
            "explanation": "Combine like terms and simplify the expression."
        })
    else:
        steps.append({
            "step_number": step_num,
            "title": "Expression",
            "expression": to_latex(result),
            "explanation": "The expression is already fully simplified."
        })

    return {
        "answer": to_latex(result),
        "steps": steps
    }
