import sympy as sp
from utils.helpers import to_latex, safe_parse

def solve_arithmetic(query: str) -> dict:
    expr = safe_parse(query, evaluate=False)
    evaluated = safe_parse(query, evaluate=True)
    
    steps = []
    step_num = 1
    
    if isinstance(expr, sp.Add):
        args = expr.args
        if len(args) == 2 and all(isinstance(arg, sp.core.numbers.Integer) for arg in args):
            a, b = args
            
            str_a = str(a)
            str_b = str(b)
            
            steps.append({
                "step_number": step_num,
                "title": "Write both numbers.",
                "expression": f"\\begin{{matrix}} & {str_a} \\\\ + & {str_b} \\end{{matrix}}",
                "explanation": "Align the numbers by place value."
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
                
                if carry > 0:
                    exp = f"{val_a} + {val_b} + {carry} = {sum_val}"
                else:
                    exp = f"{val_a} + {val_b} = {sum_val}"
                    
                explanation = f"Write {write_val}"
                if new_carry > 0:
                    explanation += f"<br>Carry {new_carry}"
                    
                steps.append({
                    "step_number": step_num,
                    "title": f"Add {place_name}.",
                    "expression": exp,
                    "explanation": explanation
                })
                step_num += 1
                carry = new_carry
                
            if carry > 0:
                place_name = places[max_len] if max_len < len(places) else f"10^{max_len}s"
                steps.append({
                    "step_number": step_num,
                    "title": f"Add {place_name}.",
                    "expression": str(carry),
                    "explanation": "Write the final carry."
                })
                step_num += 1
                
            return {
                "answer": to_latex(evaluated),
                "steps": steps
            }

    # Fallback for generic arithmetic
    steps.append({
        "step_number": step_num,
        "title": "Concept Used",
        "expression": to_latex(expr),
        "explanation": "Basic arithmetic operations following the order of operations (PEMDAS/BODMAS)."
    })
    step_num += 1
    
    steps.append({
        "step_number": step_num,
        "title": "Evaluation",
        "expression": f"{to_latex(expr)} = {to_latex(evaluated)}",
        "explanation": "Calculate the result of the arithmetic expression."
    })
    
    return {
        "answer": to_latex(evaluated),
        "steps": steps
    }
