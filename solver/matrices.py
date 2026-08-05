import sympy as sp
import re
from utils.helpers import to_latex, safe_parse
from utils.errors import ApstinError

def format_matrix_latex(mat):
    """Helper to convert a SymPy matrix or expression into a formatted LaTeX bmatrix string."""
    if hasattr(mat, 'shape'):
        rows, cols = mat.shape
        row_strs = []
        for i in range(rows):
            row_strs.append(" & ".join(to_latex(mat[i, j]) for j in range(cols)))
        return "\\begin{bmatrix} " + (r" \\ " if hasattr(mat, 'shape') else " \\\\ ").join(row_strs) + " \\end{bmatrix}"
    return to_latex(mat)

def solve_matrices(query: str) -> dict:
    raw_query = query.strip()
    query = raw_query.replace('matrix', 'Matrix')
    
    # Wrap raw list of lists like [[1,2],[3,4]] with Matrix(...) if missing
    if '[[' in query and 'Matrix' not in query:
        query = re.sub(r'(\[\[.*?\]\])', r'Matrix(\1)', query)

    lower_q = query.lower()

    # 1. Transpose Operation
    if lower_q.startswith('transpose(') or lower_q.endswith('.t') or lower_q.endswith('^t'):
        inner_str = re.sub(r'^(transpose\(|\()|\)(\.t|\^t)?$', '', query, flags=re.IGNORECASE).strip()
        try:
            mat = safe_parse(inner_str)
            if isinstance(mat, sp.MatrixBase):
                trans_mat = mat.T
                steps = [
                    {
                        "step_number": 1,
                        "title": "Matrix Transpose Definition",
                        "expression": f"{format_matrix_latex(mat)}^T",
                        "explanation": "Swap rows and columns so entry (i, j) becomes entry (j, i)."
                    },
                    {
                        "step_number": 2,
                        "title": "Final Transposed Matrix",
                        "expression": f"{format_matrix_latex(mat)}^T = {format_matrix_latex(trans_mat)}",
                        "explanation": "Result of swapping rows and columns."
                    }
                ]
                return {
                    "answer": format_matrix_latex(trans_mat),
                    "steps": steps
                }
        except Exception:
            pass

    # 2. Binary Matrix Operations (+, -, *)
    op = None
    if '+' in query and query.count('Matrix') >= 2:
        op = '+'
    elif '-' in query and query.count('Matrix') >= 2 and not query.startswith('-'):
        op = '-'
    elif '*' in query and query.count('Matrix') >= 2:
        op = '*'

    if op:
        parts = query.split(op, 1)
        try:
            matA_expr = safe_parse(parts[0].strip())
            matB_expr = safe_parse(parts[1].strip())
        except Exception:
            matA_expr, matB_expr = None, None

        if isinstance(matA_expr, sp.MatrixBase) and isinstance(matB_expr, sp.MatrixBase):
            latex_op = " + " if op == '+' else (" - " if op == '-' else " \\times ")
            
            if op in ['+', '-']:
                if matA_expr.shape != matB_expr.shape:
                    raise ApstinError(f"Matrix dimensions must match for addition/subtraction. Matrix A is {matA_expr.shape[0]}x{matA_expr.shape[1]} and Matrix B is {matB_expr.shape[0]}x{matB_expr.shape[1]}.")

                rows, cols = matA_expr.shape
                result_mat = matA_expr + matB_expr if op == '+' else matA_expr - matB_expr
                op_str = "+" if op == '+' else "-"
                
                elem_matrix_rows = []
                calc_lines = []

                for i in range(rows):
                    row_items = []
                    for j in range(cols):
                        a_v = matA_expr[i, j]
                        b_v = matB_expr[i, j]
                        res_v = result_mat[i, j]
                        row_items.append(f"{to_latex(a_v)} {op_str} {to_latex(b_v)}")
                        calc_lines.append(f"\\text{{Entry }} ({i+1}, {j+1}): & \\quad {to_latex(a_v)} {op_str} {to_latex(b_v)} = {to_latex(res_v)}")
                    elem_matrix_rows.append(" & ".join(row_items))

                elem_matrix_latex = "\\begin{bmatrix} " + (r" \\ " if True else " \\\\ ").join(elem_matrix_rows) + " \\end{bmatrix}"
                aligned_calc_latex = "\\begin{aligned}\n" + (r" \\" + "\n").join(calc_lines) + "\n\\end{aligned}"

                steps = [
                    {
                        "step_number": 1,
                        "title": f"Matrix {'Addition' if op == '+' else 'Subtraction'}",
                        "expression": f"{format_matrix_latex(matA_expr)}{latex_op}{format_matrix_latex(matB_expr)}",
                        "explanation": f"{'Add' if op == '+' else 'Subtract'} corresponding elements of the matrices."
                    },
                    {
                        "step_number": 2,
                        "title": "Set up element-by-element operations",
                        "expression": elem_matrix_latex,
                        "explanation": f"{'Add' if op == '+' else 'Subtract'} elements in identical row and column positions."
                    },
                    {
                        "step_number": 3,
                        "title": "Evaluate each position",
                        "expression": aligned_calc_latex,
                        "explanation": "Compute the individual arithmetic values for each entry."
                    },
                    {
                        "step_number": 4,
                        "title": "Construct final result matrix",
                        "expression": f"{format_matrix_latex(matA_expr)}{latex_op}{format_matrix_latex(matB_expr)} = {format_matrix_latex(result_mat)}",
                        "explanation": "Place computed values into the resulting matrix."
                    }
                ]

                return {
                    "answer": format_matrix_latex(result_mat),
                    "steps": steps
                }

            elif op == '*':
                r1, c1 = matA_expr.shape
                r2, c2 = matB_expr.shape
                if c1 != r2:
                    raise ApstinError(f"Cannot multiply {r1}x{c1} matrix with {r2}x{c2} matrix. Inner dimensions must match.")

                result_mat = matA_expr * matB_expr
                calc_lines = []
                elem_matrix_rows = []

                for i in range(r1):
                    row_items = []
                    for j in range(c2):
                        dot_terms = [f"({to_latex(matA_expr[i, k])} \\times {to_latex(matB_expr[k, j])})" for k in range(c1)]
                        dot_str = " + ".join(dot_terms)
                        res_v = result_mat[i, j]
                        row_items.append(dot_str)
                        calc_lines.append(f"c_{{{i+1},{j+1}}} = {dot_str} = {to_latex(res_v)}")
                    elem_matrix_rows.append(" & ".join(row_items))

                elem_matrix_latex = "\\begin{bmatrix} " + (r" \\ " if True else " \\\\ ").join(elem_matrix_rows) + " \\end{bmatrix}"
                aligned_calc_latex = "\\begin{aligned}\n" + (r" \\" + "\n").join(calc_lines) + "\n\\end{aligned}"

                steps = [
                    {
                        "step_number": 1,
                        "title": "Matrix Multiplication Concept",
                        "expression": f"{format_matrix_latex(matA_expr)} \\times {format_matrix_latex(matB_expr)}",
                        "explanation": "Multiply each row of the left matrix by each column of the right matrix."
                    },
                    {
                        "step_number": 2,
                        "title": "Dimension Check",
                        "expression": f"({r1} \\times {c1}) \\cdot ({r2} \\times {c2}) \\implies ({r1} \\times {c2}) \\quad \\checkmark",
                        "explanation": "Inner dimensions match, multiplication is valid."
                    },
                    {
                        "step_number": 3,
                        "title": "Calculate Entry Dot Products",
                        "expression": aligned_calc_latex,
                        "explanation": "Compute the sum of products for each entry."
                    },
                    {
                        "step_number": 4,
                        "title": "Intermediate Matrix Form",
                        "expression": elem_matrix_latex,
                        "explanation": "Substitute dot product expressions into matrix position."
                    },
                    {
                        "step_number": 5,
                        "title": "Final Result Matrix",
                        "expression": f"{format_matrix_latex(matA_expr)} \\times {format_matrix_latex(matB_expr)} = {format_matrix_latex(result_mat)}",
                        "explanation": "Evaluated product matrix."
                    }
                ]

                return {
                    "answer": format_matrix_latex(result_mat),
                    "steps": steps
                }

    # 3. Determinant Operation
    if lower_q.startswith('det(') or 'determinant' in lower_q:
        inner_str = re.sub(r'^(det|determinant)\(|\)$', '', query, flags=re.IGNORECASE).strip()
        mat = safe_parse(inner_str)
        if isinstance(mat, sp.MatrixBase):
            det_val = mat.det()
            rows, cols = mat.shape
            if rows == 2 and cols == 2:
                a, b, c, d = mat[0, 0], mat[0, 1], mat[1, 0], mat[1, 1]
                aligned_entries = f"\\begin{{aligned}} a &= {to_latex(a)}, \\quad b = {to_latex(b)} " + r" \\" + f"\n c &= {to_latex(c)}, \\quad d = {to_latex(d)} \\end{{aligned}}"
                steps = [
                    {
                        "step_number": 1,
                        "title": "2x2 Determinant Formula",
                        "expression": f"\\det{format_matrix_latex(mat)} = ad - bc",
                        "explanation": "Multiply diagonal elements and subtract off-diagonal product."
                    },
                    {
                        "step_number": 2,
                        "title": "Identify Matrix Elements",
                        "expression": aligned_entries,
                        "explanation": "Extract individual entries."
                    },
                    {
                        "step_number": 3,
                        "title": "Evaluate Formula",
                        "expression": f"({to_latex(a)} \\times {to_latex(d)}) - ({to_latex(b)} \\times {to_latex(c)}) = {to_latex(a*d)} - {to_latex(b*c)} = {to_latex(det_val)}",
                        "explanation": "Compute the determinant value."
                    },
                    {
                        "step_number": 4,
                        "title": "Final Result",
                        "expression": f"\\det{format_matrix_latex(mat)} = {to_latex(det_val)}",
                        "explanation": "Calculated determinant."
                    }
                ]
            else:
                steps = [
                    {
                        "step_number": 1,
                        "title": "Determinant Evaluation",
                        "expression": f"\\det{format_matrix_latex(mat)} = {to_latex(det_val)}",
                        "explanation": f"Calculate the determinant of the {rows}x{cols} matrix."
                    }
                ]
            return {
                "answer": to_latex(det_val),
                "steps": steps
            }

    # 4. Inverse Operation
    if lower_q.startswith('inv(') or '**-1' in query:
        inner_str = re.sub(r'^inv\(|\)$', '', query, flags=re.IGNORECASE).strip()
        mat = safe_parse(inner_str)
        if isinstance(mat, sp.MatrixBase):
            det_val = mat.det()
            if det_val == 0:
                raise ApstinError("Matrix is singular (determinant = 0) and does not have an inverse.")
            inv_mat = mat.inv()
            steps = [
                {
                    "step_number": 1,
                    "title": "Matrix Inverse Formula",
                    "expression": f"{format_matrix_latex(mat)}^{{-1}} = \\frac{{1}}{{\\det(A)}} \\text{{adj}}(A)",
                    "explanation": "Formula for matrix inverse."
                },
                {
                    "step_number": 2,
                    "title": "Determinant Check",
                    "expression": f"\\det(A) = {to_latex(det_val)} \\quad (\\neq 0 \\implies \\text{{Invertible}})",
                    "explanation": "Check matrix invertibility."
                },
                {
                    "step_number": 3,
                    "title": "Final Inverse Matrix",
                    "expression": f"{format_matrix_latex(mat)}^{{-1}} = {format_matrix_latex(inv_mat)}",
                    "explanation": "Evaluated inverse matrix."
                }
            ]
            return {
                "answer": format_matrix_latex(inv_mat),
                "steps": steps
            }

    # 5. Fallback / Single Matrix Parsing
    try:
        expr = safe_parse(query, evaluate=False)
        evaluated = expr.doit() if hasattr(expr, 'doit') else expr
        if isinstance(evaluated, sp.MatrixBase):
            rows, cols = evaluated.shape
            return {
                "answer": format_matrix_latex(evaluated),
                "steps": [
                    {
                        "step_number": 1,
                        "title": "Matrix Representation",
                        "expression": format_matrix_latex(evaluated),
                        "explanation": f"{rows} \\times {cols} matrix."
                    }
                ]
            }
        else:
            return {
                "answer": to_latex(evaluated),
                "steps": [
                    {
                        "step_number": 1,
                        "title": "Evaluation",
                        "expression": f"{to_latex(expr)} = {to_latex(evaluated)}",
                        "explanation": "Result of matrix expression."
                    }
                ]
            }
    except Exception as e:
        raise ApstinError("Could not evaluate matrix expression. Please check matrix syntax, e.g. Matrix([[1,2],[3,4]]).")
