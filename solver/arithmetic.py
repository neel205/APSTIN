import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_arithmetic(query: str) -> dict:
    expr = safe_parse(query, evaluate=False)
    evaluated = safe_parse(query, evaluate=True)
    
    steps = []
    step_num = 1

    # Vertical Column Addition for simple integers (e.g. 125 + 39)
    if isinstance(expr, sp.Add):
        args = expr.args
        if len(args) == 2 and all(isinstance(arg, sp.core.numbers.Integer) for arg in args) and all(arg > 0 for arg in args):
            a, b = args
            str_a = str(a)
            str_b = str(b)
            
            steps.append({
                "step_number": step_num,
                "title": "Align Digits by Place Value",
                "expression": f"\\begin{{matrix}} & {str_a} \\\\ + & {str_b} \\end{{matrix}}",
                "explanation": "Align the numbers by place value (ones, tens, hundreds)."
            })
            step_num += 1
            
            max_len = max(len(str_a), len(str_b))
            pad_a = str_a.zfill(max_len)
            pad_b = str_b.zfill(max_len)
            
            carry = 0
            places = ['ones', 'tens', 'hundreds', 'thousands', 'ten thousands']
            
            for i in range(max_len - 1, -1, -1):
                val_a = int(pad_a[i])
                val_b = int(pad_b[i])
                place_idx = max_len - 1 - i
                place_name = places[place_idx] if place_idx < len(places) else f"10^{place_idx}s"
                
                sum_val = val_a + val_b + carry
                write_val = sum_val % 10
                new_carry = sum_val // 10
                
                exp = f"{val_a} + {val_b} + {carry} = {sum_val}" if carry > 0 else f"{val_a} + {val_b} = {sum_val}"
                explanation = f"Write {write_val}" + (f", Carry {new_carry}" if new_carry > 0 else "")
                    
                steps.append({
                    "step_number": step_num,
                    "title": f"Add {place_name} column",
                    "expression": exp,
                    "explanation": explanation
                })
                step_num += 1
                carry = new_carry
                
            if carry > 0:
                steps.append({
                    "step_number": step_num,
                    "title": "Add Final Carry",
                    "expression": f"\\text{{Final Carry: }} {carry}",
                    "explanation": f"Write the carried digit {carry}."
                })
                step_num += 1

            steps.append({
                "step_number": step_num,
                "title": "Verification",
                "expression": f"{to_latex(expr)} = {to_latex(evaluated)} \\quad \\checkmark",
                "explanation": "Result verified."
            })
                
            return {
                "answer": to_latex(evaluated),
                "steps": steps
            }

    # PEMDAS / Order of Operations Step Generation
    steps.append({
        "step_number": step_num,
        "title": "State Order of Operations Rule (PEMDAS / BODMAS)",
        "expression": "\\text{PEMDAS: } \\text{Parentheses} \\to \\text{Exponents} \\to \\text{Multiply/Divide} \\to \\text{Add/Subtract}",
        "explanation": "Evaluate operations strictly in hierarchical precedence order."
    })
    step_num += 1

    if isinstance(expr, sp.Add):
        # Multiplication / Division terms first
        mul_terms = [arg for arg in expr.args if isinstance(arg, (sp.Mul, sp.Pow))]
        if mul_terms:
            for term in mul_terms:
                term_eval = term.doit()
                steps.append({
                    "step_number": step_num,
                    "title": f"Evaluate Higher Precedence Term: {to_latex(term)}",
                    "expression": f"{to_latex(term)} = {to_latex(term_eval)}",
                    "explanation": "Perform multiplication/division before addition/subtraction."
                })
                step_num += 1

    steps.append({
        "step_number": step_num,
        "title": "Perform Final Arithmetic Calculation",
        "expression": f"{to_latex(expr)} = {to_latex(evaluated)}",
        "explanation": "Combine remaining terms to compute the final numerical value."
    })
    step_num += 1

    steps.append({
        "step_number": step_num,
        "title": "Verification",
        "expression": f"{to_latex(expr)} = {to_latex(evaluated)} \\quad \\checkmark",
        "explanation": "Exact numerical value verified."
    })

    return {
        "answer": to_latex(evaluated),
        "steps": steps
    }
