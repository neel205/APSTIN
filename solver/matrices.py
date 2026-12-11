import sympy as sp
import re
import ast
from utils.helpers import to_latex, safe_parse
from utils.errors import ApstinError

def format_matrix_latex(mat):
    """Helper to convert a SymPy matrix or expression into a formatted LaTeX bmatrix string."""
    if hasattr(mat, 'shape'):
        rows, cols = mat.shape
        row_strs = []
        for i in range(rows):
            row_strs.append(" & ".join(to_latex(mat[i, j]) for j in range(cols)))
        return "\\begin{bmatrix} " + r" \\ ".join(row_strs) + " \\end{bmatrix}"
    return to_latex(mat)

def format_matrix_expression_latex(text):
    if not text:
        return ""
    s = str(text).strip()

    def repl_matrix(match):
        raw = match.group(0)
        if not raw.startswith('Matrix'):
            raw = f'Matrix({raw})'
        try:
            m = safe_parse(raw)
            if isinstance(m, sp.MatrixBase):
                return format_matrix_latex(m)
        except Exception:
            pass
        return match.group(0)

    pattern = r'Matrix\s*\(\s*\[\[.*?\]\]\s*\)|\[\[.*?\]\]'
    res = re.sub(pattern, repl_matrix, s, flags=re.DOTALL)

    res = re.sub(r'(?<=\\end\{bmatrix\})\s*\*\s*(?=\\begin\{bmatrix\})', r' \\times ', res)
    res = re.sub(r'(?<=\\end\{bmatrix\})\s*\+\s*(?=\\begin\{bmatrix\})', r' + ', res)
    res = re.sub(r'(?<=\\end\{bmatrix\})\s*-\s*(?=\\begin\{bmatrix\})', r' - ', res)
    res = re.sub(r'(?<=\\end\{bmatrix\})\s*=\s*(?=\\begin\{bmatrix\})', r' = ', res)
    return res

def solve_matrices(query: str) -> dict:
    raw_query = query.strip()
    query = raw_query.replace('matrix', 'Matrix')
    lower_q = query.lower()

    # 1. Handle standalone operations on a single matrix if simple
    if lower_q.startswith('transpose(') or lower_q.endswith('.t') or lower_q.endswith('^t'):
        inner_str = re.sub(r'^(transpose\(|\()|\)(\.t|\^t)?$', '', query, flags=re.IGNORECASE).strip()
        if not inner_str.startswith('Matrix') and '[[' in inner_str:
            inner_str = f'Matrix({inner_str})'
        try:
            mat = safe_parse(inner_str)
            if isinstance(mat, sp.MatrixBase):
                trans_mat = mat.T
                steps = [
                    {'step_number': 1, 'title': 'Step 1 — Matrix Transpose Definition', 'expression': f'{format_matrix_latex(mat)}^T', 'explanation': 'Swap rows and columns so entry (i, j) becomes entry (j, i).'},
                    {'step_number': 2, 'title': 'Step 2 — Final Transposed Matrix', 'expression': f'{format_matrix_latex(mat)}^T = {format_matrix_latex(trans_mat)}', 'explanation': 'Result of swapping rows and columns.'}
                ]
                return {'answer': format_matrix_latex(trans_mat), 'steps': steps}
        except Exception:
            pass

    if lower_q.startswith('det(') or lower_q.startswith('determinant('):
        inner_str = re.sub(r'^(det|determinant)\(|\)$', '', query, flags=re.IGNORECASE).strip()
        if not inner_str.startswith('Matrix') and '[[' in inner_str:
            inner_str = f'Matrix({inner_str})'
        try:
            mat = safe_parse(inner_str)
            if isinstance(mat, sp.MatrixBase):
                det_val = mat.det()
                rows, cols = mat.shape
                if rows == 2 and cols == 2:
                    a, b, c, d = mat[0, 0], mat[0, 1], mat[1, 0], mat[1, 1]
                    aligned_entries = f'\\begin{{aligned}} a &= {to_latex(a)}, \\quad b = {to_latex(b)} ' + r' \\' + f'\n c &= {to_latex(c)}, \\quad d = {to_latex(d)} \\end{{aligned}}'
                    steps = [
                        {'step_number': 1, 'title': 'Step 1 — 2x2 Determinant Formula', 'expression': f'\\det{format_matrix_latex(mat)} = ad - bc', 'explanation': 'Multiply diagonal elements and subtract off-diagonal product.'},
                        {'step_number': 2, 'title': 'Step 2 — Identify Matrix Elements', 'expression': aligned_entries, 'explanation': 'Extract individual entries.'},
                        {'step_number': 3, 'title': 'Step 3 — Evaluate Formula', 'expression': f'({to_latex(a)} \\times {to_latex(d)}) - ({to_latex(b)} \\times {to_latex(c)}) = {to_latex(a*d)} - {to_latex(b*c)} = {to_latex(det_val)}', 'explanation': 'Compute the determinant value.'},
                        {'step_number': 4, 'title': 'Step 4 — Final Result', 'expression': f'\\det{format_matrix_latex(mat)} = {to_latex(det_val)}', 'explanation': 'Calculated determinant.'}
                    ]
                else:
                    steps = [{'step_number': 1, 'title': 'Step 1 — Determinant Evaluation', 'expression': f'\\det{format_matrix_latex(mat)} = {to_latex(det_val)}', 'explanation': f'Calculate determinant of {rows}x{cols} matrix.'}]
                return {'answer': to_latex(det_val), 'steps': steps}
        except Exception:
            pass

    if lower_q.startswith('inv(') or lower_q.endswith('**-1') or lower_q.endswith('^-1'):
        inner_str = re.sub(r'^(inv\(|\()|\)(\*\*-1|\^-1)?$', '', query, flags=re.IGNORECASE).strip()
        if not inner_str.startswith('Matrix') and '[[' in inner_str:
            inner_str = f'Matrix({inner_str})'
        try:
            mat = safe_parse(inner_str)
            if isinstance(mat, sp.MatrixBase):
                det_val = mat.det()
                if det_val == 0:
                    raise ApstinError('Matrix is singular (determinant = 0) and does not have an inverse.')
                inv_mat = mat.inv()
                steps = [
                    {'step_number': 1, 'title': 'Step 1 — Matrix Inverse Formula', 'expression': f'{format_matrix_latex(mat)}^{{-1}} = \\frac{{1}}{{\\det(A)}} \\text{{adj}}(A)', 'explanation': 'Formula for matrix inverse.'},
                    {'step_number': 2, 'title': 'Step 2 — Determinant Check', 'expression': f'\\det(A) = {to_latex(det_val)} \\quad (\\neq 0 \\implies \\text{{Invertible}})', 'explanation': 'Check matrix invertibility.'},
                    {'step_number': 3, 'title': 'Step 3 — Final Inverse Matrix', 'expression': f'{format_matrix_latex(mat)}^{{-1}} = {format_matrix_latex(inv_mat)}', 'explanation': 'Evaluated inverse matrix.'}
                ]
                return {'answer': format_matrix_latex(inv_mat), 'steps': steps}
        except Exception:
            pass

    # 2. Extract matrix literals into placeholders M1, M2...
    mats = {}
    m_counter = 0

    def parse_matrix_match(match):
        nonlocal m_counter
        m_counter += 1
        name = f'M{m_counter}'
        raw_mat = match.group(0)
        if not raw_mat.startswith('Matrix'):
            raw_mat = f'Matrix({raw_mat})'
        mat_obj = safe_parse(raw_mat)
        if not isinstance(mat_obj, sp.MatrixBase):
            raise ApstinError(f'Invalid matrix syntax: {match.group(0)}')
        mats[name] = mat_obj
        return name

    query_normalized = re.sub(r'\b(transpose|det|determinant|inv)\b', lambda m: m.group(1).lower(), query, flags=re.IGNORECASE)
    pattern = r'Matrix\s*\(\s*\[\[.*?\]\]\s*\)|\[\[.*?\]\]'
    sym_query = re.sub(pattern, parse_matrix_match, query_normalized, flags=re.DOTALL)

    if not mats:
        try:
            expr = safe_parse(query)
            if isinstance(expr, sp.MatrixBase):
                return {
                    'answer': format_matrix_latex(expr),
                    'steps': [{'step_number': 1, 'title': 'Step 1 — Matrix Representation', 'expression': format_matrix_latex(expr), 'explanation': f'{expr.shape[0]}x{expr.shape[1]} matrix.'}]
                }
            else:
                return {'answer': to_latex(expr), 'steps': [{'step_number': 1, 'title': 'Step 1 — Evaluation', 'expression': to_latex(expr), 'explanation': 'Evaluated expression.'}]}
        except Exception:
            raise ApstinError('Could not evaluate matrix expression. Please check matrix syntax, e.g. Matrix([[1,2],[3,4]]).')

    if len(mats) == 1 and sym_query.strip() in mats:
        single_mat = mats[sym_query.strip()]
        return {
            'answer': format_matrix_latex(single_mat),
            'steps': [{'step_number': 1, 'title': 'Step 1 — Matrix Representation', 'expression': format_matrix_latex(single_mat), 'explanation': f'{single_mat.shape[0]}x{single_mat.shape[1]} matrix.'}]
        }

    # 3. AST Parser & Sequential Evaluation according to mathematical precedence
    try:
        tree = ast.parse(sym_query, mode='eval')
    except Exception as parse_err:
        raise ApstinError(f'Syntax error in matrix expression: {parse_err}')

    steps = []
    r_counter = 0
    env = dict(mats)

    def eval_node(node):
        nonlocal r_counter
        if isinstance(node, ast.Name):
            return node.id, env[node.id]
        elif isinstance(node, ast.Constant):
            return str(node.value), node.value
        elif isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                name, val = eval_node(node.operand)
                if isinstance(val, sp.MatrixBase):
                    r_counter += 1
                    r_name = f'R{r_counter}'
                    res = -val
                    steps.append({
                        'step_number': r_counter,
                        'title': f'Step {r_counter} — Negate Matrix',
                        'expression': f'-{format_matrix_latex(val)} = {format_matrix_latex(res)}',
                        'explanation': 'Negate all elements of the matrix.'
                    })
                    env[r_name] = res
                    return r_name, res
                else:
                    return f'-{name}', -val
        elif isinstance(node, ast.Call):
            func_name = node.func.id if isinstance(node.func, ast.Name) else ''
            if func_name in ('transpose', 'det', 'inv') and len(node.args) == 1:
                name_arg, val_arg = eval_node(node.args[0])
                if not isinstance(val_arg, sp.MatrixBase):
                    raise ApstinError(f'Operation {func_name} requires a matrix argument.')
                r_counter += 1
                r_name = f'R{r_counter}'
                if func_name == 'transpose':
                    res = val_arg.T
                    steps.append({
                        'step_number': r_counter,
                        'title': f'Step {r_counter} — Matrix Transpose ({r_name})',
                        'expression': f'{format_matrix_latex(val_arg)}^T = {format_matrix_latex(res)}',
                        'explanation': 'Swap rows and columns.'
                    })
                    env[r_name] = res
                    return r_name, res
                elif func_name == 'inv':
                    if val_arg.det() == 0:
                        raise ApstinError(f'Matrix inverse failed at Step {r_counter}: Matrix is singular (determinant = 0) and cannot be inverted.')
                    res = val_arg.inv()
                    steps.append({
                        'step_number': r_counter,
                        'title': f'Step {r_counter} — Matrix Inverse ({r_name})',
                        'expression': f'{format_matrix_latex(val_arg)}^{{-1}} = {format_matrix_latex(res)}',
                        'explanation': 'Calculate matrix inverse.'
                    })
                    env[r_name] = res
                    return r_name, res
                elif func_name == 'det':
                    res = val_arg.det()
                    steps.append({
                        'step_number': r_counter,
                        'title': f'Step {r_counter} — Matrix Determinant ({r_name})',
                        'expression': f'\\det{format_matrix_latex(val_arg)} = {to_latex(res)}',
                        'explanation': 'Calculate matrix determinant value.'
                    })
                    env[r_name] = res
                    return r_name, res
        elif isinstance(node, ast.BinOp):
            name_L, val_L = eval_node(node.left)
            name_R, val_R = eval_node(node.right)

            # Scalar arithmetic
            if not isinstance(val_L, sp.MatrixBase) and not isinstance(val_R, sp.MatrixBase):
                if isinstance(node.op, ast.Add): return f'({name_L} + {name_R})', val_L + val_R
                if isinstance(node.op, ast.Sub): return f'({name_L} - {name_R})', val_L - val_R
                if isinstance(node.op, ast.Mult): return f'({name_L} * {name_R})', val_L * val_R
                if isinstance(node.op, ast.Div): return f'({name_L} / {name_R})', val_L / val_R

            # Scalar * Matrix or Matrix * Scalar
            if (isinstance(val_L, (int, float, sp.Expr)) and isinstance(val_R, sp.MatrixBase)) or \
               (isinstance(val_R, (int, float, sp.Expr)) and isinstance(val_L, sp.MatrixBase)):
                r_counter += 1
                r_name = f'R{r_counter}'
                scalar = val_L if isinstance(val_L, (int, float, sp.Expr)) else val_R
                mat = val_R if isinstance(val_L, (int, float, sp.Expr)) else val_L
                res = scalar * mat if isinstance(val_L, (int, float, sp.Expr)) else mat * scalar
                steps.append({
                    'step_number': r_counter,
                    'title': f'Step {r_counter} — Scalar Multiplication ({r_name})',
                    'expression': f'{to_latex(scalar)} \\times {format_matrix_latex(mat)} = {format_matrix_latex(res)}',
                    'explanation': f'Multiply each entry of the matrix by scalar {scalar}.'
                })
                env[r_name] = res
                return r_name, res

            # Matrix-Matrix operations
            if isinstance(val_L, sp.MatrixBase) and isinstance(val_R, sp.MatrixBase):
                r_counter += 1
                r_name = f'R{r_counter}'
                step_title_prefix = 'First Required Operation' if r_counter == 1 else 'Continue with Previous Result'

                if isinstance(node.op, ast.Add):
                    if val_L.shape != val_R.shape:
                        raise ApstinError(f'Matrix addition failed at Step {r_counter}: Matrix A ({val_L.shape[0]}x{val_L.shape[1]}) and Matrix B ({val_R.shape[0]}x{val_R.shape[1]}). Dimensions must match for addition.')
                    res = val_L + val_R
                    rows, cols = val_L.shape

                    elem_matrix_rows = []
                    calc_lines = []
                    for i in range(rows):
                        row_items = []
                        for j in range(cols):
                            a_v, b_v, r_v = val_L[i, j], val_R[i, j], res[i, j]
                            row_items.append(f"{to_latex(a_v)} + {to_latex(b_v)}")
                            calc_lines.append(f"{to_latex(a_v)} + {to_latex(b_v)} &= {to_latex(r_v)}")
                        elem_matrix_rows.append(" & ".join(row_items))

                    elem_matrix_latex = "\\begin{bmatrix} " + r" \\ ".join(elem_matrix_rows) + " \\end{bmatrix}"
                    aligned_calc = '\\begin{aligned}\n' + (r' \\' + '\n').join(calc_lines) + '\n\\end{aligned}'

                    if len(mats) == 2 and r_counter == 1:
                        steps.extend([
                            {
                                'step_number': 1,
                                'title': 'Step 1 — Matrix Addition Definition',
                                'expression': f'{format_matrix_latex(val_L)} + {format_matrix_latex(val_R)}',
                                'explanation': 'Add corresponding elements of the matrices.'
                            },
                            {
                                'step_number': 2,
                                'title': 'Step 2 — Set up element-by-element addition',
                                'expression': elem_matrix_latex,
                                'explanation': 'Add elements in identical row and column positions.'
                            },
                            {
                                'step_number': 3,
                                'title': 'Step 3 — Evaluate each position',
                                'expression': aligned_calc,
                                'explanation': 'Compute individual entry values.'
                            },
                            {
                                'step_number': 4,
                                'title': 'Step 4 — Final Result Matrix',
                                'expression': f'{format_matrix_latex(val_L)} + {format_matrix_latex(val_R)} = {format_matrix_latex(res)}',
                                'explanation': 'Evaluated sum matrix.'
                            }
                        ])
                    else:
                        steps.append({
                            'step_number': r_counter,
                            'title': f'Step {r_counter} — {step_title_prefix}: Addition ({r_name})',
                            'expression': f'{format_matrix_latex(val_L)} + {format_matrix_latex(val_R)} = {elem_matrix_latex} = {format_matrix_latex(res)}',
                            'explanation': f'Position-by-position arithmetic:\n\n{aligned_calc}'
                        })
                    env[r_name] = res
                    return r_name, res

                elif isinstance(node.op, ast.Sub):
                    if val_L.shape != val_R.shape:
                        raise ApstinError(f'Matrix subtraction failed at Step {r_counter}: Matrix A ({val_L.shape[0]}x{val_L.shape[1]}) and Matrix B ({val_R.shape[0]}x{val_R.shape[1]}). Dimensions must match for subtraction.')
                    res = val_L - val_R
                    rows, cols = val_L.shape

                    elem_matrix_rows = []
                    calc_lines = []
                    for i in range(rows):
                        row_items = []
                        for j in range(cols):
                            a_v, b_v, r_v = val_L[i, j], val_R[i, j], res[i, j]
                            row_items.append(f"{to_latex(a_v)} - {to_latex(b_v)}")
                            calc_lines.append(f"{to_latex(a_v)} - {to_latex(b_v)} &= {to_latex(r_v)}")
                        elem_matrix_rows.append(" & ".join(row_items))

                    elem_matrix_latex = "\\begin{bmatrix} " + r" \\ ".join(elem_matrix_rows) + " \\end{bmatrix}"
                    aligned_calc = '\\begin{aligned}\n' + (r' \\' + '\n').join(calc_lines) + '\n\\end{aligned}'

                    if len(mats) == 2 and r_counter == 1:
                        steps.extend([
                            {
                                'step_number': 1,
                                'title': 'Step 1 — Matrix Subtraction Definition',
                                'expression': f'{format_matrix_latex(val_L)} - {format_matrix_latex(val_R)}',
                                'explanation': 'Subtract corresponding elements of the matrices.'
                            },
                            {
                                'step_number': 2,
                                'title': 'Step 2 — Set up element-by-element subtraction',
                                'expression': elem_matrix_latex,
                                'explanation': 'Subtract elements in identical row and column positions.'
                            },
                            {
                                'step_number': 3,
                                'title': 'Step 3 — Evaluate each position',
                                'expression': aligned_calc,
                                'explanation': 'Compute individual entry values.'
                            },
                            {
                                'step_number': 4,
                                'title': 'Step 4 — Final Result Matrix',
                                'expression': f'{format_matrix_latex(val_L)} - {format_matrix_latex(val_R)} = {format_matrix_latex(res)}',
                                'explanation': 'Evaluated difference matrix.'
                            }
                        ])
                    else:
                        steps.append({
                            'step_number': r_counter,
                            'title': f'Step {r_counter} — {step_title_prefix}: Subtraction ({r_name})',
                            'expression': f'{format_matrix_latex(val_L)} - {format_matrix_latex(val_R)} = {elem_matrix_latex} = {format_matrix_latex(res)}',
                            'explanation': f'Position-by-position arithmetic:\n\n{aligned_calc}'
                        })
                    env[r_name] = res
                    return r_name, res

                elif isinstance(node.op, ast.Mult):
                    r1, c1 = val_L.shape
                    r2, c2 = val_R.shape
                    if c1 != r2:
                        raise ApstinError(f'Matrix multiplication failed at Step {r_counter}: Cannot multiply {r1}x{c1} matrix with {r2}x{c2} matrix. Inner dimensions must match (columns of left matrix {c1} must equal rows of right matrix {r2}).')
                    res = val_L * val_R

                    elem_matrix_rows = []
                    calc_lines = []
                    for i in range(r1):
                        row_items = []
                        for j in range(c2):
                            dot_terms = [f"({to_latex(val_L[i, k])} \\times {to_latex(val_R[k, j])})" for k in range(c1)]
                            plus_join = " + ".join(dot_terms)
                            row_items.append(plus_join)
                            calc_lines.append(f"{plus_join} &= {to_latex(res[i, j])}")
                        elem_matrix_rows.append(" & ".join(row_items))

                    elem_matrix_latex = "\\begin{bmatrix} " + r" \\ ".join(elem_matrix_rows) + " \\end{bmatrix}"
                    aligned_calc = '\\begin{aligned}\n' + (r' \\' + '\n').join(calc_lines) + '\n\\end{aligned}'

                    if len(mats) == 2 and r_counter == 1:
                        steps.extend([
                            {
                                'step_number': 1,
                                'title': 'Step 1 — Matrix Multiplication Concept',
                                'expression': f'{format_matrix_latex(val_L)} \\times {format_matrix_latex(val_R)}',
                                'explanation': 'Multiply each row of the left matrix by each column of the right matrix.'
                            },
                            {
                                'step_number': 2,
                                'title': 'Step 2 — Dimension Check',
                                'expression': f'({r1} \\times {c1}) \\cdot ({r2} \\times {c2}) \\implies ({r1} \\times {c2}) \\quad \\checkmark',
                                'explanation': 'Inner dimensions match, multiplication is valid.'
                            },
                            {
                                'step_number': 3,
                                'title': 'Step 3 — Intermediate Form',
                                'expression': elem_matrix_latex,
                                'explanation': 'Substitute row-by-column dot product expressions into matrix positions.'
                            },
                            {
                                'step_number': 4,
                                'title': 'Step 4 — Calculate Entry Dot Products',
                                'expression': aligned_calc,
                                'explanation': 'Compute the sum of products for each position.'
                            },
                            {
                                'step_number': 5,
                                'title': 'Step 5 — Final Result Matrix',
                                'expression': f'{format_matrix_latex(val_L)} \\times {format_matrix_latex(val_R)} = {format_matrix_latex(res)}',
                                'explanation': 'Evaluated product matrix.'
                            }
                        ])
                    else:
                        steps.append({
                            'step_number': r_counter,
                            'title': f'Step {r_counter} — {step_title_prefix}: Multiplication ({r_name})',
                            'expression': f'{format_matrix_latex(val_L)} \\times {format_matrix_latex(val_R)} = {elem_matrix_latex} = {format_matrix_latex(res)}',
                            'explanation': f'Row-by-column dot products:\n\n{aligned_calc}'
                        })
                    env[r_name] = res
                    return r_name, res

    final_name, final_res = eval_node(tree.body)

    return {
        'problem': format_matrix_expression_latex(raw_query),
        'answer': format_matrix_latex(final_res) if isinstance(final_res, sp.MatrixBase) else to_latex(final_res),
        'steps': steps
    }
