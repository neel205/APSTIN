import sympy as sp

x = sp.Symbol('x')

def diff_steps(expr, var, step_num=1):
    steps = []
    
    if expr.is_constant():
        steps.append({"step_number": step_num, "title": "Constant Rule", "expression": f"\\frac{{d}}{{dx}}({sp.latex(expr)}) = 0", "explanation": "The derivative of a constant is zero."})
        return steps, step_num + 1, 0
        
    if isinstance(expr, sp.Symbol) and expr == var:
        steps.append({"step_number": step_num, "title": "Power Rule", "expression": f"\\frac{{d}}{{dx}}({sp.latex(expr)}) = 1", "explanation": "The derivative of x is 1."})
        return steps, step_num + 1, 1
        
    if isinstance(expr, sp.Add):
        steps.append({"step_number": step_num, "title": "Sum Rule", "expression": f"\\frac{{d}}{{dx}}({sp.latex(expr)})", "explanation": "Differentiate each term separately."})
        step_num += 1
        deriv_sum = 0
        for arg in expr.args:
            sub_steps, step_num, sub_deriv = diff_steps(arg, var, step_num)
            steps.extend(sub_steps)
            deriv_sum += sub_deriv
            
        steps.append({"step_number": step_num, "title": "Combine terms.", "expression": sp.latex(deriv_sum), "explanation": "Sum the derivatives of individual terms."})
        return steps, step_num + 1, deriv_sum
        
    if isinstance(expr, sp.Mul):
        # Product Rule for two terms (simplified)
        if len(expr.args) == 2:
            u, v = expr.args
            
            # Constant multiple rule
            if u.is_constant():
                steps.append({"step_number": step_num, "title": "Constant Multiple Rule", "expression": f"{sp.latex(u)} \\cdot \\frac{{d}}{{dx}}({sp.latex(v)})", "explanation": "Factor out the constant."})
                step_num += 1
                sub_steps, step_num, v_deriv = diff_steps(v, var, step_num)
                steps.extend(sub_steps)
                return steps, step_num, u * v_deriv
                
            steps.append({"step_number": step_num, "title": "Product Rule", "expression": "\\frac{d}{dx}(uv) = u'v + uv'", "explanation": "Apply the product rule."})
            step_num += 1
            
            u_steps, step_num, u_deriv = diff_steps(u, var, step_num)
            steps.extend(u_steps)
            
            v_steps, step_num, v_deriv = diff_steps(v, var, step_num)
            steps.extend(v_steps)
            
            deriv = u_deriv * v + u * v_deriv
            steps.append({"step_number": step_num, "title": "Substitute and combine.", "expression": sp.latex(deriv), "explanation": "Substitute derivatives back into the product rule formula."})
            return steps, step_num + 1, deriv

expr = sp.sin(x) * x
steps, _, _ = diff_steps(expr, x)
for s in steps:
    print(s['title'])
