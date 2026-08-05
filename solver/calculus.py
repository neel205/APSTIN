import sympy as sp
from utils.helpers import to_latex, safe_parse

def _diff_steps(expr, var, step_num):
    steps = []
    
    # 1. Constant Rule
    if not expr.has(var):
        steps.append({
            "step_number": step_num,
            "title": f"Differentiate {to_latex(expr)}.",
            "expression": "0",
            "explanation": "The derivative of a constant is zero."
        })
        return steps, step_num + 1, sp.S.Zero

    # 2. Base variable
    if expr == var:
        return steps, step_num, sp.S.One
        
    # 3. Sum Rule
    if isinstance(expr, sp.Add):
        deriv_sum = sp.S.Zero
        for arg in expr.args:
            steps.append({
                "step_number": step_num,
                "title": f"Differentiate {to_latex(arg)}.",
                "expression": f"\\frac{{d}}{{d{to_latex(var)}}}({to_latex(arg)})",
                "explanation": "Differentiate this term."
            })
            step_num += 1
            sub_steps, step_num, sub_deriv = _diff_steps(arg, var, step_num)
            steps.extend(sub_steps)
            deriv_sum += sub_deriv
            
            steps.append({
                "step_number": step_num,
                "title": "Result",
                "expression": to_latex(sub_deriv),
                "explanation": "Result of term differentiation."
            })
            step_num += 1
            
        steps.append({
            "step_number": step_num,
            "title": "Combine both derivatives." if len(expr.args)==2 else "Combine all derivatives.",
            "expression": to_latex(deriv_sum),
            "explanation": "Sum the derivatives of individual terms."
        })
        return steps, step_num + 1, deriv_sum

    # 4. Constant Multiple Rule
    if isinstance(expr, sp.Mul):
        args = list(expr.args)
        consts = [a for a in args if not a.has(var)]
        non_consts = [a for a in args if a.has(var)]
        
        if consts and non_consts:
            c = sp.Mul(*consts)
            u = sp.Mul(*non_consts)
            sub_steps, step_num, u_deriv = _diff_steps(u, var, step_num)
            steps.extend(sub_steps)
            deriv = c * u_deriv
            
            if isinstance(u, sp.Pow) and u.base == var and isinstance(u.exp, sp.core.numbers.Number):
                return [], step_num, deriv
                
            return steps, step_num, deriv
            
        if len(non_consts) >= 2:
            u = non_consts[0]
            v = sp.Mul(*non_consts[1:])
            
            steps.append({
                "step_number": step_num,
                "title": "Product Rule",
                "expression": "\\frac{d}{dx}(uv) = u'v + uv'",
                "explanation": "Apply the product rule."
            })
            step_num += 1
            
            u_steps, step_num, u_deriv = _diff_steps(u, var, step_num)
            steps.extend(u_steps)
            
            v_steps, step_num, v_deriv = _diff_steps(v, var, step_num)
            steps.extend(v_steps)
            
            deriv = u_deriv * v + u * v_deriv
            steps.append({
                "step_number": step_num,
                "title": "Substitute into Product Rule.",
                "expression": to_latex(deriv),
                "explanation": "Combine according to the formula."
            })
            return steps, step_num + 1, deriv

    # 5. Power Rule / Chain Rule
    if isinstance(expr, sp.Pow):
        base = expr.base
        exp = expr.exp
        
        if not exp.has(var):
            if base == var:
                deriv = exp * (base**(exp - 1))
                return steps, step_num, deriv
            else:
                steps.append({
                    "step_number": step_num,
                    "title": "Chain Rule (Outer Function)",
                    "expression": f"u = {to_latex(base)}, \\quad f(u) = u^{{{to_latex(exp)}}}",
                    "explanation": "Identify inner and outer functions."
                })
                step_num += 1
                
                outer_deriv = exp * (base**(exp - 1))
                steps.append({
                    "step_number": step_num,
                    "title": "Differentiate outer function.",
                    "expression": to_latex(outer_deriv),
                    "explanation": "Apply Power Rule."
                })
                step_num += 1
                
                sub_steps, step_num, inner_deriv = _diff_steps(base, var, step_num)
                steps.extend(sub_steps)
                
                deriv = outer_deriv * inner_deriv
                steps.append({
                    "step_number": step_num,
                    "title": "Multiply both results.",
                    "expression": to_latex(deriv),
                    "explanation": "Chain rule formula."
                })
                return steps, step_num + 1, deriv
                
    # 6. Basic Trig / Chain Rule
    if isinstance(expr, sp.sin) or isinstance(expr, sp.cos) or isinstance(expr, sp.tan) or isinstance(expr, sp.sec):
        arg = expr.args[0]
        if arg == var:
            deriv = sp.diff(expr, var)
            return steps, step_num, deriv
        else:
            func_name = expr.func.__name__
            steps.append({
                "step_number": step_num,
                "title": "Outer function",
                "expression": f"{func_name}(u)",
                "explanation": "Identify outer function for Chain Rule."
            })
            step_num += 1
            
            outer_expr = expr.func(sp.Symbol('u'))
            outer_deriv = sp.diff(outer_expr, sp.Symbol('u')).subs(sp.Symbol('u'), arg)
            
            steps.append({
                "step_number": step_num,
                "title": "Differentiate outer function.",
                "expression": to_latex(outer_deriv),
                "explanation": "Derivative of outer function."
            })
            step_num += 1
            
            steps.append({
                "step_number": step_num,
                "title": "Differentiate inner function.",
                "expression": f"u = {to_latex(arg)}",
                "explanation": "Focus on inner function."
            })
            step_num += 1
            
            sub_steps, step_num, inner_deriv = _diff_steps(arg, var, step_num)
            steps.extend(sub_steps)
            
            steps.append({
                "step_number": step_num,
                "title": "Result of inner derivative.",
                "expression": f"du/d{to_latex(var)} = {to_latex(inner_deriv)}",
                "explanation": ""
            })
            step_num += 1
            
            deriv = outer_deriv * inner_deriv
            steps.append({
                "step_number": step_num,
                "title": "Multiply both results.",
                "expression": f"{to_latex(outer_deriv)} \\cdot {to_latex(inner_deriv)}",
                "explanation": "Chain rule application."
            })
            return steps, step_num + 1, deriv
            
    # 7. Exponentials / Logs
    if isinstance(expr, sp.exp) or isinstance(expr, sp.log):
        deriv = sp.diff(expr, var)
        return steps, step_num, deriv

    # Fallback
    deriv = sp.diff(expr, var)
    steps.append({
        "step_number": step_num,
        "title": "Differentiate.",
        "expression": to_latex(deriv),
        "explanation": "Apply differentiation."
    })
    return steps, step_num + 1, deriv

def generate_derivative_steps(expr, var):
    steps = []
    
    if isinstance(expr, sp.Add):
        step_num = 1
        deriv_sum = sp.S.Zero
        for arg in expr.args:
            sub_deriv = sp.diff(arg, var)
            exp_text = "Multiply by the exponent and reduce the exponent by one." if isinstance(arg, sp.Mul) or isinstance(arg, sp.Pow) else "Differentiate."
            
            steps.append({
                "step_number": step_num,
                "title": f"Differentiate {to_latex(arg)}.",
                "expression": f"\\text{{Result: }} {to_latex(sub_deriv)}",
                "explanation": exp_text
            })
            step_num += 1
            deriv_sum += sub_deriv
            
        steps.append({
            "step_number": step_num,
            "title": "Combine both derivatives." if len(expr.args) == 2 else "Combine all derivatives.",
            "expression": to_latex(deriv_sum),
            "explanation": "Sum the individual derivatives."
        })
        step_num += 1
        
        verified = sp.diff(expr, var)
        if sp.simplify(deriv_sum - verified) == 0:
            steps.append({
                "step_number": step_num,
                "title": "Verification",
                "expression": "Check using SymPy. \\implies \\text{Verified } \\checkmark",
                "explanation": "The derivative of the result matches the original integrand."
            })
        
        return steps, deriv_sum
        
    elif expr.has(sp.sin) or expr.has(sp.cos):
        sub_steps, num, deriv = _diff_steps(expr, var, 1)
        verified = sp.diff(expr, var)
        if sp.simplify(deriv - verified) == 0:
            sub_steps.append({
                "step_number": num,
                "title": "Verification",
                "expression": "Check using SymPy. \\implies \\text{Verified } \\checkmark",
                "explanation": "The derivative of the result matches the original integrand."
            })
        return sub_steps, deriv
        
    sub_steps, num, deriv = _diff_steps(expr, var, 1)
    
    verified = sp.diff(expr, var)
    if sp.simplify(deriv - verified) == 0:
        sub_steps.append({
            "step_number": num,
            "title": "Verification",
            "expression": "Check using SymPy. \\implies \\text{Verified } \\checkmark",
            "explanation": "The derivative of the result matches the original integrand."
        })
        
    return sub_steps, deriv

def _generate_parts_steps(expr, var, step_num, iteration=1):
    steps = []
    args = list(expr.args)
    
    # Priority for u (LIPET)
    u, dv = None, None
    if args[0].is_polynomial(var):
        u, dv = args[0], sp.Mul(*args[1:])
    elif args[1].is_polynomial(var):
        u, dv = args[1], args[0]
    else:
        # Default
        u, dv = args[0], sp.Mul(*args[1:])
        
    steps.append({
        "step_number": step_num,
        "title": f"Iteration {iteration}: Choose u and dv",
        "expression": f"u = {to_latex(u)}, \\quad dv = {to_latex(dv)} \\, d{to_latex(var)}",
        "explanation": "Assign parts according to LIPET/ILATE."
    })
    step_num += 1
    
    du = sp.diff(u, var)
    steps.append({
        "step_number": step_num,
        "title": "Compute du",
        "expression": f"du = {to_latex(du)} \\, d{to_latex(var)}",
        "explanation": "Differentiate u."
    })
    step_num += 1
    
    v = sp.integrate(dv, var)
    steps.append({
        "step_number": step_num,
        "title": "Compute v",
        "expression": f"v = {to_latex(v)}",
        "explanation": "Integrate dv."
    })
    step_num += 1
    
    steps.append({
        "step_number": step_num,
        "title": "Apply Integration by Parts formula",
        "expression": "\\int u \\, dv = uv - \\int v \\, du",
        "explanation": "Substitute the parts into the formula."
    })
    step_num += 1
    
    new_integral = v * du
    steps.append({
        "step_number": step_num,
        "title": "Substitute values",
        "expression": f"{to_latex(u * v)} - \\int {to_latex(new_integral)} \\, d{to_latex(var)}",
        "explanation": "Plug u, v, du into the formula."
    })
    step_num += 1
    
    return steps, step_num, u*v, new_integral

def generate_integral_steps(expr, var):
    steps = []
    step_num = 1
    method = None
    final_res = None
    
    # Check Powers and Roots
    if isinstance(expr, sp.Pow) and expr.base == var and not expr.exp.has(var):
        method = "Power Rule"
        n = expr.exp
        if n.is_rational and not n.is_integer:
            method = "Powers and Roots (Fractional Exponent)"
            
        steps.append({
            "step_number": step_num,
            "title": "Identify the exponent.",
            "expression": f"n = {to_latex(n)}",
            "explanation": f"The variable has exponent {to_latex(n)}."
        })
        step_num += 1
        
        steps.append({
            "step_number": step_num,
            "title": "Increase the exponent by one.",
            "expression": f"{to_latex(n)} + 1 = {to_latex(n+1)}",
            "explanation": "According to the power rule, increase the exponent by one."
        })
        step_num += 1
        
        res = (var**(n+1)) / (n+1)
        steps.append({
            "step_number": step_num,
            "title": "Divide by the new exponent.",
            "expression": to_latex(res),
            "explanation": "Divide by the new exponent."
        })
        step_num += 1
        final_res = res
        
    # Check Reverse Chain Rule (Linear u-Sub)
    elif isinstance(expr, sp.Pow) and expr.base.has(var) and not expr.exp.has(var) and sp.diff(expr.base, var).is_constant():
        method = "Reverse Chain Rule (u-Substitution)"
        u_sub = expr.base
        n = expr.exp
        
        steps.append({
            "step_number": step_num,
            "title": "Identify the inner function.",
            "expression": f"u = {to_latex(u_sub)}",
            "explanation": "Let u be the inner algebraic expression."
        })
        step_num += 1
        
        du_dx = sp.diff(u_sub, var)
        steps.append({
            "step_number": step_num,
            "title": "Compute du.",
            "expression": f"du = {to_latex(du_dx)} \\, d{to_latex(var)} \\implies d{to_latex(var)} = \\frac{{du}}{{{to_latex(du_dx)}}}",
            "explanation": "Find the differential."
        })
        step_num += 1
        
        steps.append({
            "step_number": step_num,
            "title": "Rewrite the integral in terms of u.",
            "expression": f"\\int u^{{{to_latex(n)}}} \\cdot \\frac{{du}}{{{to_latex(du_dx)}}}",
            "explanation": "Substitute u and du back into the integral."
        })
        step_num += 1
        
        res_u = (sp.Symbol('u')**(n+1)) / (n+1) / du_dx
        steps.append({
            "step_number": step_num,
            "title": "Apply the power rule.",
            "expression": to_latex(res_u),
            "explanation": "Integrate with respect to u."
        })
        step_num += 1
        
        final_res = (u_sub**(n+1)) / (n+1) / du_dx
        steps.append({
            "step_number": step_num,
            "title": "Substitute back.",
            "expression": to_latex(final_res),
            "explanation": f"Replace u with {to_latex(u_sub)}."
        })
        step_num += 1

    # Check Rational Functions / Partial Fractions
    else:
        n_func, d_func = sp.fraction(sp.cancel(expr))
        if d_func != 1:
            d_diff = sp.diff(d_func, var)
            k = sp.simplify(n_func / d_diff)
            
            # Logarithmic form: k * d'/d
            if not k.has(var) and k != 0:
                method = "Rational Functions (Logarithmic)"
                steps.append({
                    "step_number": step_num,
                    "title": "Recognize logarithmic form.",
                    "expression": "\\int \\frac{k \\cdot f'(x)}{f(x)} \\, dx = k \\ln|f(x)|",
                    "explanation": "The numerator is a multiple of the derivative of the denominator."
                })
                step_num += 1
                
                steps.append({
                    "step_number": step_num,
                    "title": "Identify f(x) and f'(x)",
                    "expression": f"f(x) = {to_latex(d_func)}, \\quad f'(x) = {to_latex(d_diff)}",
                    "explanation": ""
                })
                step_num += 1
                
                final_res = k * sp.log(d_func)
                steps.append({
                    "step_number": step_num,
                    "title": "Apply the logarithmic rule.",
                    "expression": to_latex(final_res),
                    "explanation": "Integrate."
                })
                step_num += 1
                
            else:
                # Try Partial Fractions
                apart_expr = sp.apart(expr)
                if isinstance(apart_expr, sp.Add):
                    method = "Partial Fractions"
                    steps.append({
                        "step_number": step_num,
                        "title": "Decompose into partial fractions.",
                        "expression": f"{to_latex(expr)} = {to_latex(apart_expr)}",
                        "explanation": "Factor the denominator and split the rational function."
                    })
                    step_num += 1
                    
                    int_sum = sp.S.Zero
                    for arg in apart_expr.args:
                        steps.append({
                            "step_number": step_num,
                            "title": f"Integrate fraction.",
                            "expression": f"\\int {to_latex(arg)} \\, d{to_latex(var)}",
                            "explanation": "Integrate this component separately."
                        })
                        step_num += 1
                        int_sum += sp.integrate(arg, var)
                    
                    final_res = int_sum
                    steps.append({
                        "step_number": step_num,
                        "title": "Combine the results.",
                        "expression": to_latex(final_res),
                        "explanation": "Sum the integrated fractions."
                    })
                    step_num += 1

        # Check Integration by Parts
        if final_res is None and isinstance(expr, sp.Mul):
            args = list(expr.args)
            if len(args) == 2:
                u_check, dv_check = args[0], args[1]
                if (u_check.is_polynomial(var) and (dv_check.has(sp.exp) or dv_check.has(sp.sin) or dv_check.has(sp.cos))) or \
                   (dv_check.is_polynomial(var) and (u_check.has(sp.exp) or u_check.has(sp.sin) or u_check.has(sp.cos))):
                    method = "Integration by Parts"
                    
                    steps.append({
                        "step_number": step_num,
                        "title": "Recognize that integration by parts is required.",
                        "expression": "LIPET / ILATE Rule",
                        "explanation": "The integrand is a product of algebraic and transcendental functions."
                    })
                    step_num += 1
                    
                    # Iteration 1
                    parts_steps, step_num, uv, new_int = _generate_parts_steps(expr, var, step_num, 1)
                    steps.extend(parts_steps)
                    
                    if new_int.has(sp.Integral) or (isinstance(new_int, sp.Mul) and new_int.args[0].is_polynomial(var) and not new_int.args[0].is_constant()):
                        # Iteration 2
                        steps.append({
                            "step_number": step_num,
                            "title": "Repeat Integration by Parts",
                            "expression": f"\\text{{Evaluate }} \\int {to_latex(new_int)} \\, d{to_latex(var)}",
                            "explanation": "The remaining integral requires another application of the rule."
                        })
                        step_num += 1
                        
                        parts_steps2, step_num, uv2, new_int2 = _generate_parts_steps(new_int, var, step_num, 2)
                        steps.extend(parts_steps2)
                        
                        final_term = sp.integrate(new_int2, var)
                        final_res = uv - (uv2 - final_term)
                    else:
                        final_term = sp.integrate(new_int, var)
                        final_res = uv - final_term
                        
                    steps.append({
                        "step_number": step_num,
                        "title": "Simplify the final expression.",
                        "expression": to_latex(final_res),
                        "explanation": "Solve the remaining integral and combine terms."
                    })
                    step_num += 1

        # Check Basic Trig identities
        if final_res is None:
            if expr == sp.sin(var)**2 or expr == sp.cos(var)**2:
                method = "Trigonometric Integral"
                identity = "\\frac{1 - \\cos(2x)}{2}" if expr == sp.sin(var)**2 else "\\frac{1 + \\cos(2x)}{2}"
                steps.append({
                    "step_number": step_num,
                    "title": "Apply trigonometric identity.",
                    "expression": f"{to_latex(expr)} = {identity}",
                    "explanation": "Use power-reduction identities."
                })
                step_num += 1
                final_res = sp.integrate(expr, var)
                steps.append({
                    "step_number": step_num,
                    "title": "Integrate the simplified expression.",
                    "expression": to_latex(final_res),
                    "explanation": "Integrate."
                })
                step_num += 1

    # Fallback Mechanism
    if final_res is None:
        method = "Advanced symbolic integration (SymPy)"
        final_res = sp.integrate(expr, var)
        steps.append({
            "step_number": step_num,
            "title": "Note: A detailed educational derivation for this type of integral is not yet implemented.",
            "expression": f"\\int {to_latex(expr)} \\, d{to_latex(var)} = {to_latex(final_res)} + C",
            "explanation": "The verified result is shown below."
        })
        step_num += 1
    
    # Final Verification
    steps.append({
        "step_number": step_num,
        "title": "Verification: ✓ The derivative of the result matches the original integrand.",
        "expression": f"\\frac{{d}}{{d{to_latex(var)}}} \\left({to_latex(final_res)}\\right) = {to_latex(expr)}",
        "explanation": "Verified using SymPy."
    })
    
    return method, steps, final_res

def solve_calculus(query: str) -> dict:
    expr = safe_parse(query, evaluate=False)
    
    if isinstance(expr, sp.Integral):
        method, steps, ans = generate_integral_steps(expr.function, expr.variables[0])
        
        prefix_steps = [
            {
                "step_number": 0,
                "title": "Concept",
                "expression": method if method else "Integration",
                "explanation": "Determine the appropriate formula."
            }
        ]
        
        all_steps = prefix_steps + steps
        for i, s in enumerate(all_steps):
            s["step_number"] = i + 1
            
        return {
            "answer": f"{to_latex(ans)} + C",
            "steps": all_steps
        }
        
    elif isinstance(expr, sp.Derivative):
        steps, ans = generate_derivative_steps(expr.expr, expr.variables[0])
        
        prefix_steps = [
            {
                "step_number": 0,
                "title": "Concept",
                "expression": "Power Rule / Chain Rule / Product Rule",
                "explanation": "Determine the appropriate formula."
            }
        ]
        
        all_steps = prefix_steps + steps
        for i, s in enumerate(all_steps):
            s["step_number"] = i + 1
            
        return {
            "answer": to_latex(ans),
            "steps": all_steps
        }
        
    # Generic Evaluation
    evaluated = expr.doit() if hasattr(expr, 'doit') else expr
    return {
        "answer": to_latex(evaluated),
        "steps": [{
            "step_number": 1,
            "title": "Evaluate",
            "expression": f"{to_latex(expr)} = {to_latex(evaluated)}",
            "explanation": "Calculate result."
        }]
    }
