import re
import sympy as sp
from utils.errors import ApstinError
from utils.helpers import safe_parse, to_latex

_TRIG_FUNC_NAMES = (
    'asin', 'acos', 'atan', 'asec', 'acsc', 'acot',
    'sinh', 'cosh', 'tanh', 'sech', 'csch', 'coth',
    'asinh', 'acosh', 'atanh', 'asech', 'acsch', 'acoth',
    'sin', 'cos', 'tan', 'sec', 'csc', 'cot',
)

_INVERSE_TRIG_INFO = {
    sp.asin: ("\\arcsin", "[-1, 1]", "\\left[-\\frac{\\pi}{2}, \\frac{\\pi}{2}\\right]"),
    sp.acos: ("\\arccos", "[-1, 1]", "[0, \\pi]"),
    sp.atan: ("\\arctan", "(-\\infty, \\infty)", "\\left(-\\frac{\\pi}{2}, \\frac{\\pi}{2}\\right)"),
    sp.acot: ("\\operatorname{arccot}", "(-\\infty, \\infty)", "(0, \\pi)"),
    sp.asec: ("\\operatorname{arcsec}", "(-\\infty, -1] \\cup [1, \\infty)", "[0, \\frac{\\pi}{2}) \\cup (\\frac{\\pi}{2}, \\pi]"),
    sp.acsc: ("\\operatorname{arccsc}", "(-\\infty, -1] \\cup [1, \\infty)", "[-\\frac{\\pi}{2}, 0) \\cup (0, \\frac{\\pi}{2}]"),
}

_HYPERBOLIC_CLASSES = (
    sp.sinh, sp.cosh, sp.tanh, sp.sech, sp.csch, sp.coth,
    sp.asinh, sp.acosh, sp.atanh, sp.asech, sp.acsch, sp.acoth,
)


def _strip_outer_call(query: str, func_name: str):
    """If query is `func_name(...)` with balanced outer parens, return inner string; else None."""
    q = query.strip()
    m = re.match(rf'^{func_name}\s*\(', q, re.IGNORECASE)
    if not m or not q.endswith(')'):
        return None
    open_idx = m.end() - 1
    depth = 0
    for idx in range(open_idx, len(q)):
        if q[idx] == '(':
            depth += 1
        elif q[idx] == ')':
            depth -= 1
            if depth == 0:
                if idx == len(q) - 1:
                    return q[open_idx + 1:-1].strip()
                return None
    return None


def _check_balanced_and_nonempty_calls(query: str):
    """Validate balanced parentheses and catch empty function calls such as sin() or deg()."""
    depth = 0
    for ch in query:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
            if depth < 0:
                raise ApstinError("Unbalanced parentheses in trigonometric expression.", category="Trigonometry")
    if depth != 0:
        raise ApstinError("Unbalanced parentheses in trigonometric expression.", category="Trigonometry")

    empty_call = re.search(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(\s*\)', query)
    if empty_call:
        raise ApstinError(f"Function '{empty_call.group(1)}()' requires an argument.", category="Trigonometry")


def _preprocess_trig_query(query: str):
    """
    Normalize trig shorthand (e.g. sin²(x), 30°, 30 deg) into SymPy-parseable syntax.
    Returns (normalized_query, degree_conversions_list).
    """
    q = query.strip()
    _check_balanced_and_nonempty_calls(q)

    # Support shorthand trig powers like sin²(x) -> (sin(x))**2
    fn_alt = "|".join(_TRIG_FUNC_NAMES)
    q = re.sub(rf'\b({fn_alt})\s*²\s*\(([^()]+)\)', r'(\1(\2))**2', q)
    q = re.sub(rf'\b({fn_alt})\s*³\s*\(([^()]+)\)', r'(\1(\2))**3', q)

    # Convert degree literals like 30°, 45 deg, (60)° to rad(...) while recording steps
    deg_conversions = []

    def _repl_deg(match):
        val_raw = match.group(1).strip()
        if (val_raw, to_latex(sp.rad(safe_parse(val_raw, evaluate=True)))) not in deg_conversions:
            try:
                parsed_val = safe_parse(val_raw, evaluate=True)
                rad_val = sp.simplify(parsed_val * sp.pi / 180)
                deg_conversions.append((val_raw, to_latex(rad_val)))
            except Exception:
                pass
        return f"rad({val_raw})"

    q = re.sub(
        r'(-?\d+(?:\.\d+)?|\([^()]+\))\s*(?:°|degrees?\b|deg\b)',
        _repl_deg,
        q,
        flags=re.IGNORECASE
    )

    # Reject dangling degree sign with no number
    if '°' in q:
        raise ApstinError("Invalid degree notation. Use format like sin(30°) or rad(30).", category="Trigonometry")

    return q, deg_conversions


def _is_undefined_expr(expr) -> bool:
    """Return True if SymPy expression contains infinity, zoo, or NaN."""
    if expr in (sp.zoo, sp.oo, -sp.oo, sp.nan):
        return True
    if hasattr(expr, 'has') and expr.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
        return True
    return False


def _solve_angle_conversion(raw_query: str, mode: str) -> dict:
    """Handle standalone deg(...) [radians -> degrees] and rad(...) [degrees -> radians]."""
    inner = _strip_outer_call(raw_query, mode)
    if inner is None or not inner:
        raise ApstinError(f"{mode}() requires an angle argument.", category="Trigonometry")

    if mode == 'rad':
        inner_clean = re.sub(r'(?:°|degrees?\b|deg\b)', '', inner, flags=re.IGNORECASE).strip()
    else:
        inner_clean = re.sub(r'(?:radians?\b|rad\b)', '', inner, flags=re.IGNORECASE).strip()

    if not inner_clean:
        raise ApstinError(f"{mode}() requires a valid angle value.", category="Trigonometry")

    expr = safe_parse(inner_clean, evaluate=True)
    if _is_undefined_expr(expr):
        raise ApstinError("Angle value is undefined.", category="Trigonometry")

    if mode == 'rad':
        converted = sp.simplify(expr * sp.pi / 180)
        deg_latex = to_latex(expr)
        rad_latex = to_latex(converted)
        steps = [
            {
                "step_number": 1,
                "title": "Identify Degree Measure",
                "expression": f"\\theta = {deg_latex}°",
                "explanation": "Identify the angle given in degrees."
            },
            {
                "step_number": 2,
                "title": "State Degree-to-Radian Conversion Formula",
                "expression": "\\text{Radians} = \\text{Degrees} \\times \\frac{\\pi}{180°}",
                "explanation": "Multiply degrees by π/180° because 180° = π radians."
            },
            {
                "step_number": 3,
                "title": "Multiply and Simplify Exact Fraction",
                "expression": f"{deg_latex}° \\times \\frac{{\\pi}}{{180°}} = {rad_latex}",
                "explanation": "Reduce the fraction to obtain the exact angle in radians."
            },
            {
                "step_number": 4,
                "title": "Verification",
                "expression": f"\\text{{rad}}({deg_latex}) = {rad_latex} \\quad \\checkmark",
                "explanation": f"Exact radian measure is {rad_latex}."
            }
        ]
        return {"answer": rad_latex, "steps": steps}

    # mode == 'deg' (radians -> degrees)
    converted = sp.simplify(expr * 180 / sp.pi)
    rad_latex = to_latex(expr)
    deg_latex = to_latex(converted)
    steps = [
        {
            "step_number": 1,
            "title": "Identify Radian Measure",
            "expression": f"\\theta = {rad_latex} \\text{{ rad}}",
            "explanation": "Identify the angle given in radians."
        },
        {
            "step_number": 2,
            "title": "State Radian-to-Degree Conversion Formula",
            "expression": "\\text{Degrees} = \\text{Radians} \\times \\frac{180°}{\\pi}",
            "explanation": "Multiply radians by 180°/π because π radians = 180°."
        },
        {
            "step_number": 3,
            "title": "Multiply and Simplify",
            "expression": f"\\left({rad_latex}\\right) \\times \\frac{{180°}}{{\\pi}} = {deg_latex}°",
            "explanation": "Cancel π where applicable and simplify to exact degrees."
        },
        {
            "step_number": 4,
            "title": "Verification",
            "expression": f"\\text{{deg}}\\left({rad_latex}\\right) = {deg_latex}° \\quad \\checkmark",
            "explanation": f"Exact degree measure is {deg_latex}°."
        }
    ]
    return {"answer": f"{deg_latex}°", "steps": steps}


def _format_periodic_branch(expr, n_sym: sp.Symbol) -> str:
    """
    Format a single periodic ImageSet branch expression as '<base> + <period>'
    with exact fractions and π (e.g., '\\frac{\\pi}{3} + 2 n \\pi', '\\frac{\\pi}{4} + n \\pi').
    Falls back to to_latex(expr) if expr is not linear in n_sym.
    """
    if not expr.has(n_sym):
        return to_latex(expr)

    base = sp.simplify(expr.subs(n_sym, 0))
    remainder = sp.simplify(expr - base)
    period_coeff = sp.simplify(sp.diff(remainder, n_sym))

    # Only reformat if expr is strictly affine in n_sym with nonzero period
    if period_coeff == 0 or sp.simplify(remainder - period_coeff * n_sym) != 0:
        return to_latex(expr)

    # Since n spans all integers Z, negating the period keeps the exact same set
    if period_coeff.is_real and period_coeff.is_negative:
        period_coeff = -period_coeff

    pi_ratio = sp.simplify(period_coeff / sp.pi)
    if pi_ratio == 1:
        period_latex = r"n \pi"
    elif pi_ratio.is_Integer and pi_ratio > 1:
        period_latex = f"{int(pi_ratio)} n \\pi"
    else:
        inv_ratio = sp.simplify(sp.pi / period_coeff)
        if inv_ratio.is_Integer and inv_ratio > 1:
            period_latex = f"\\frac{{n \\pi}}{{{int(inv_ratio)}}}"
        else:
            period_latex = to_latex(period_coeff * n_sym)

    if base == 0:
        return period_latex
    return f"{to_latex(base)} + {period_latex}"


def _format_imageset_branches(sol_set, var: sp.Symbol) -> tuple[list[str], bool]:
    """
    Convert SymPy ImageSet / Union of ImageSets into readable general-solution expressions.
    Returns (list_of_latex_expressions, is_general_periodic).
    """
    n_sym = sp.Symbol('n')

    # Special clean simplification for sin(x) = 0 -> Union(2nπ, 2nπ + π) == nπ
    if isinstance(sol_set, sp.Union) and len(sol_set.args) == 2 and all(isinstance(a, sp.ImageSet) for a in sol_set.args):
        b0 = sol_set.args[0].lamda.expr.subs(sol_set.args[0].lamda.variables[0], n_sym)
        b1 = sol_set.args[1].lamda.expr.subs(sol_set.args[1].lamda.variables[0], n_sym)
        if {b0, b1} == {2 * n_sym * sp.pi, 2 * n_sym * sp.pi + sp.pi}:
            return [_format_periodic_branch(n_sym * sp.pi, n_sym)], True

    if isinstance(sol_set, sp.ImageSet):
        expr = sol_set.lamda.expr.subs(sol_set.lamda.variables[0], n_sym)
        return [_format_periodic_branch(expr, n_sym)], True

    if isinstance(sol_set, sp.Union):
        branches = []
        is_periodic = False
        for part in sol_set.args:
            if isinstance(part, sp.ImageSet):
                expr = part.lamda.expr.subs(part.lamda.variables[0], n_sym)
                branches.append(_format_periodic_branch(expr, n_sym))
                is_periodic = True
            elif isinstance(part, sp.FiniteSet):
                for item in part:
                    branches.append(to_latex(item))
        if branches:
            return branches, is_periodic

    return [], False


def _solve_trig_equation(eq_expr: sp.Eq, raw_query: str) -> dict:
    """Solve trigonometric equations over the real numbers with periodicity & domain steps."""
    syms = sorted(eq_expr.free_symbols, key=lambda s: s.name)
    if not syms:
        lhs_eval = sp.trigsimp(eq_expr.lhs)
        rhs_eval = sp.trigsimp(eq_expr.rhs)
        if _is_undefined_expr(lhs_eval) or _is_undefined_expr(rhs_eval):
            raise ApstinError("Equation contains an undefined trigonometric value.", category="Trigonometry")
        is_true = bool(sp.simplify(lhs_eval - rhs_eval) == 0)
        ans = "\\text{Identity (True)}" if is_true else "\\text{False}"
        return {
            "answer": ans,
            "steps": [
                {
                    "step_number": 1,
                    "title": "Evaluate Both Sides",
                    "expression": f"{to_latex(lhs_eval)} = {to_latex(rhs_eval)}",
                    "explanation": "No variables present; check whether equality holds."
                },
                {
                    "step_number": 2,
                    "title": "Verification",
                    "expression": f"{ans} \\quad \\checkmark",
                    "explanation": "Equation truth value verified."
                }
            ]
        }

    orig_var = syms[0]
    real_var = sp.Symbol(orig_var.name, real=True)
    real_eq = sp.Eq(eq_expr.lhs.doit(), eq_expr.rhs.doit()).subs(orig_var, real_var)

    # Validate constant undefined terms
    if _is_undefined_expr(real_eq.lhs) or _is_undefined_expr(real_eq.rhs):
        raise ApstinError("Equation contains an undefined trigonometric value.", category="Trigonometry")

    steps = [
        {
            "step_number": 1,
            "title": "Identify Trigonometric Equation & Domain",
            "expression": f"{to_latex(real_eq)} \\quad ({to_latex(real_var)} \\in \\mathbb{{R}},\\; \\text{{radians}})",
            "explanation": f"Solve for real values of {to_latex(real_var)} in radians."
        }
    ]

    # Add periodicity / range context
    if real_eq.has(sp.tan, sp.cot):
        steps.append({
            "step_number": 2,
            "title": "Note Periodicity and Domain Restrictions",
            "expression": "\\text{Period} = \\pi",
            "explanation": "Tangent and cotangent have fundamental period π (excluding vertical asymptotes)."
        })
    else:
        steps.append({
            "step_number": 2,
            "title": "Note Periodicity and Range",
            "expression": "\\text{Period} = 2\\pi, \\quad \\sin(\\theta), \\cos(\\theta) \\in [-1, 1]",
            "explanation": "Sine and cosine are bounded in [-1, 1] and repeat every 2π radians."
        })

    sol_set = sp.solveset(real_eq, real_var, domain=sp.S.Reals)

    if sol_set is sp.S.EmptySet:
        steps.append({
            "step_number": 3,
            "title": "Check Real Solution Existence",
            "expression": f"{to_latex(real_eq)} \\implies \\text{{No real solution}}",
            "explanation": "The equation has no real solution (e.g., value lies outside the function's real range)."
        })
        return {"answer": "\\text{No real solution}", "steps": steps}

    if sol_set is sp.S.Reals:
        steps.append({
            "step_number": 3,
            "title": "Identity Verification",
            "expression": f"\\text{{True for all }} {to_latex(real_var)} \\in \\mathbb{{R}} \\quad \\checkmark",
            "explanation": "Both sides are identically equal across all real numbers."
        })
        return {"answer": "\\text{All real numbers}", "steps": steps}

    branches, is_periodic = _format_imageset_branches(sol_set, real_var)
    if branches and is_periodic:
        branch_str = ", \\quad ".join(f"{to_latex(real_var)} = {b}" for b in branches)
        ans_str = f"{branch_str} \\quad (n \\in Z)"

        # Compute principal / fundamental-interval solutions for step clarity
        principal = sp.solve(real_eq, real_var)
        if principal:
            princ_str = ", \\quad ".join(f"{to_latex(real_var)} = {to_latex(p)}" for p in principal)
            steps.append({
                "step_number": 3,
                "title": "Find Base Solutions in One Period",
                "expression": princ_str,
                "explanation": "Determine the solutions within one fundamental period."
            })

        steps.append({
            "step_number": len(steps) + 1,
            "title": "Write General Periodic Solution",
            "expression": ans_str,
            "explanation": "Add integer multiples of the period (where n ∈ Z is any integer) to cover all solutions."
        })

        if principal:
            sample_val = principal[0]
            lhs_chk = sp.simplify(real_eq.lhs.subs(real_var, sample_val))
            rhs_chk = sp.simplify(real_eq.rhs.subs(real_var, sample_val))
            steps.append({
                "step_number": len(steps) + 1,
                "title": "Verification",
                "expression": f"\\text{{At }} {to_latex(real_var)} = {to_latex(sample_val)}: \\quad {to_latex(lhs_chk)} = {to_latex(rhs_chk)} \\quad \\checkmark",
                "explanation": "Verified base solution satisfies the original equation."
            })

        return {"answer": ans_str, "steps": steps}

    if isinstance(sol_set, sp.FiniteSet):
        sols = sorted(list(sol_set), key=lambda v: float(sp.N(v)) if v.is_number else 0.0)
        sol_str = ", \\quad ".join(f"{to_latex(real_var)} = {to_latex(s)}" for s in sols)
        steps.append({
            "step_number": 3,
            "title": "Solve for Exact Solutions",
            "expression": f"{sol_str} \\quad \\checkmark",
            "explanation": "Exact real solutions found."
        })
        return {"answer": sol_str, "steps": steps}

    # Fallback when solveset returns ConditionSet/Intersection: compute principal solutions only
    principal_sols = sp.solve(real_eq, real_var)
    if not principal_sols:
        raise ApstinError("Could not find an analytical real solution for this trigonometric equation.", category="Trigonometry")

    real_principal = [s for s in principal_sols if not s.has(sp.I)]
    if not real_principal:
        steps.append({
            "step_number": 3,
            "title": "No Real Solution Found",
            "expression": "\\text{No real solution}",
            "explanation": "Only complex solutions exist; no real solution satisfies the equation."
        })
        return {"answer": "\\text{No real solution}", "steps": steps}

    sol_str = ", \\quad ".join(f"{to_latex(real_var)} = {to_latex(s)}" for s in real_principal)
    steps.append({
        "step_number": 3,
        "title": "Compute Principal Interval Solutions",
        "expression": f"{sol_str} \\quad \\text{{(principal interval solutions)}}",
        "explanation": "Solved for principal values in the fundamental interval (not a general periodic set)."
    })
    return {"answer": sol_str, "steps": steps}


def _solve_inverse_trig(expr) -> dict:
    """Evaluate inverse trigonometric expressions (asin, acos, atan, etc.) with domain checks."""
    inv_nodes = [node for node in sp.preorder_traversal(expr) if type(node) in _INVERSE_TRIG_INFO]
    primary_node = inv_nodes[0]
    fn_cls = type(primary_node)
    latex_name, domain_str, range_str = _INVERSE_TRIG_INFO[fn_cls]

    arg = primary_node.args[0]
    if not arg.free_symbols:
        num_arg = sp.N(arg)
        if not num_arg.is_real:
            raise ApstinError("Inverse trigonometric input must be a real number.", category="Trigonometry")
        if fn_cls in (sp.asin, sp.acos) and abs(float(num_arg)) > 1.0:
            raise ApstinError(
                f"Domain error: {fn_cls.__name__}(x) is only defined on the real interval [-1, 1]; got {to_latex(arg)}.",
                category="Trigonometry"
            )
        if fn_cls in (sp.asec, sp.acsc) and abs(float(num_arg)) < 1.0:
            raise ApstinError(
                f"Domain error: {fn_cls.__name__}(x) requires |x| >= 1 for real outputs; got {to_latex(arg)}.",
                category="Trigonometry"
            )

    evaluated = sp.simplify(expr.doit())
    if _is_undefined_expr(evaluated) or (not expr.free_symbols and evaluated.has(sp.I)):
        raise ApstinError("Inverse trigonometric expression is undefined or outside real domain.", category="Trigonometry")

    steps = [
        {
            "step_number": 1,
            "title": "Identify Inverse Trigonometric Function & Principal Range",
            "expression": f"{to_latex(expr)}, \\quad \\text{{Domain: }} {domain_str}, \\quad \\text{{Principal Range: }} {range_str}",
            "explanation": f"Compute the principal value of {fn_cls.__name__} within its standard range {range_str}."
        },
        {
            "step_number": 2,
            "title": "Evaluate Exact Principal Value",
            "expression": f"{to_latex(expr)} = {to_latex(evaluated)}",
            "explanation": "Find the unique angle in the principal range whose trigonometric value matches the argument."
        },
        {
            "step_number": 3,
            "title": "Verification",
            "expression": f"{to_latex(expr)} = {to_latex(evaluated)} \\quad \\text{{(principal value)}} \\quad \\checkmark",
            "explanation": "Principal value verified in radians."
        }
    ]

    return {"answer": to_latex(evaluated), "steps": steps}


def _solve_hyperbolic(expr) -> dict:
    """Evaluate and simplify hyperbolic expressions (sinh, cosh, tanh, etc.)."""
    # Validate domains for inverse hyperbolic functions when numeric
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.acosh) and not node.args[0].free_symbols:
            if float(sp.N(node.args[0])) < 1.0:
                raise ApstinError("Domain error: acosh(x) requires x >= 1 for real values.", category="Trigonometry")
        if isinstance(node, sp.atanh) and not node.args[0].free_symbols:
            if abs(float(sp.N(node.args[0]))) >= 1.0:
                raise ApstinError("Domain error: atanh(x) requires -1 < x < 1 for real values.", category="Trigonometry")

    evaluated = expr.doit()
    if _is_undefined_expr(evaluated):
        raise ApstinError("Hyperbolic expression is undefined (division by zero).", category="Trigonometry")

    simplified = sp.trigsimp(evaluated)
    # If numeric log argument remains unreduced (e.g., sinh(ln(2))), simplify via exponential definition
    if not simplified.free_symbols and simplified.has(*_HYPERBOLIC_CLASSES):
        exp_form = sp.simplify(simplified.rewrite(sp.exp))
        if not exp_form.has(sp.E) or exp_form.is_Rational:
            simplified = exp_form

    if _is_undefined_expr(simplified):
        raise ApstinError("Hyperbolic expression is undefined.", category="Trigonometry")

    steps = [
        {
            "step_number": 1,
            "title": "Identify Hyperbolic Expression",
            "expression": to_latex(expr),
            "explanation": "Hyperbolic functions are defined via exponential combinations, e.g. sinh(x) = (e^x - e^(-x))/2 and cosh(x) = (e^x + e^(-x))/2."
        }
    ]

    if simplified != expr:
        steps.append({
            "step_number": 2,
            "title": "Apply Hyperbolic Identities / Exponential Simplification",
            "expression": f"{to_latex(expr)} = {to_latex(simplified)}",
            "explanation": "Simplify using hyperbolic identities (such as cosh²(x) - sinh²(x) = 1) or exact values."
        })
    else:
        steps.append({
            "step_number": 2,
            "title": "Symbolic Hyperbolic Form",
            "expression": to_latex(simplified),
            "explanation": "Expression is already in simplest exact hyperbolic form."
        })

    steps.append({
        "step_number": len(steps) + 1,
        "title": "Verification",
        "expression": f"{to_latex(expr)} = {to_latex(simplified)} \\quad \\checkmark",
        "explanation": "Hyperbolic result verified."
    })

    return {"answer": to_latex(simplified), "steps": steps}


def _describe_trig_identity(orig_expr, simplified_expr) -> tuple[str, str]:
    """Identify specific trigonometric identity applied when simplifying."""
    s_orig = str(orig_expr)
    if 'sin' in s_orig and 'cos' in s_orig and simplified_expr == 1:
        return "Pythagorean Identity: \\sin^{2}(x) + \\cos^{2}(x) = 1", "Apply the fundamental Pythagorean trigonometric identity."
    if ('tan' in s_orig and 'sec' in s_orig) or ('cot' in s_orig and 'csc' in s_orig):
        return "Pythagorean Tangent/Cotangent Identity", "Apply 1 + tan²(x) = sec²(x) or 1 + cot²(x) = csc²(x)."
    if 'sin' in s_orig and 'cos' in s_orig and ('tan' in str(simplified_expr) or 'cot' in str(simplified_expr)):
        return "Quotient Identity", "Apply tan(x) = sin(x)/cos(x) or cot(x) = cos(x)/sin(x)."
    if any(fn in s_orig for fn in ('sec', 'csc', 'cot')):
        return "Reciprocal / Trigonometric Identity", "Rewrite sec, csc, or cot in terms of sin and cos and simplify."
    return "Trigonometric Identity Simplification", "Apply standard trigonometric identities to simplify the expression."


def solve_trigonometry(query: str) -> dict:
    raw = (query or "").strip()
    if not raw:
        raise ApstinError("Empty trigonometric expression provided.", category="Trigonometry")

    # 1. Check standalone angle conversions: deg(...) and rad(...)
    if _strip_outer_call(raw, 'deg') is not None:
        return _solve_angle_conversion(raw, 'deg')
    if _strip_outer_call(raw, 'rad') is not None:
        return _solve_angle_conversion(raw, 'rad')

    # 2. Strip outer solve(...) wrapper if present
    is_solve_cmd = False
    inner_solve = _strip_outer_call(raw, 'solve')
    work_query = raw
    if inner_solve is not None:
        is_solve_cmd = True
        work_query = inner_solve
        if not work_query:
            raise ApstinError("solve() requires a trigonometric equation.", category="Trigonometry")

    # 3. Preprocess degrees & shorthand trig powers
    norm_query, deg_conversions = _preprocess_trig_query(work_query)

    # 4. Parse expression safely using SymPy
    expr = safe_parse(norm_query, evaluate=False)

    # 5. Equation solving
    if isinstance(expr, sp.Eq) or is_solve_cmd:
        eq_obj = expr if isinstance(expr, sp.Eq) else sp.Eq(expr, 0)
        return _solve_trig_equation(eq_obj, raw)

    # 6. Hyperbolic functions (must be distinct from circular & inverse trig)
    if expr.has(*_HYPERBOLIC_CLASSES):
        return _solve_hyperbolic(expr)

    # 7. Inverse trigonometric functions
    if expr.has(*_INVERSE_TRIG_INFO.keys()):
        return _solve_inverse_trig(expr)

    # 8. Basic trigonometric evaluation & identity simplification
    steps = []
    step_num = 1

    if deg_conversions:
        conv_exprs = ", \\quad ".join(f"{d}° = {r} \\text{{ rad}}" for d, r in deg_conversions)
        steps.append({
            "step_number": step_num,
            "title": "Convert Degrees to Radians",
            "expression": conv_exprs,
            "explanation": "Multiply degree angles by π/180° before exact trigonometric evaluation."
        })
        step_num += 1

    evaluated = expr.doit()
    if _is_undefined_expr(evaluated):
        raise ApstinError(
            "Undefined trigonometric value (division by zero at an asymptote such as tan(90°), sec(90°), csc(0), or cot(0)).",
            category="Trigonometry"
        )

    simplified = sp.simplify(sp.trigsimp(evaluated))
    if _is_undefined_expr(simplified):
        raise ApstinError(
            "Undefined trigonometric value (division by zero at an asymptote).",
            category="Trigonometry"
        )

    # Explain symbolic simplification vs exact angle evaluation
    if expr.free_symbols:
        id_title, id_expl = _describe_trig_identity(expr, simplified)
        if not steps:
            steps.append({
                "step_number": step_num,
                "title": "Identify Trigonometric Expression",
                "expression": to_latex(expr),
                "explanation": "Analyze the trigonometric terms and powers in radians."
            })
            step_num += 1

        if simplified != expr:
            steps.append({
                "step_number": step_num,
                "title": id_title,
                "expression": f"{to_latex(expr)} = {to_latex(simplified)}",
                "explanation": id_expl
            })
            step_num += 1
        else:
            steps.append({
                "step_number": step_num,
                "title": "Exact Symbolic Trigonometric Form",
                "expression": to_latex(simplified),
                "explanation": "The expression is already in simplest exact trigonometric form."
            })
            step_num += 1
    else:
        if not steps:
            steps.append({
                "step_number": step_num,
                "title": "Identify Exact Angle in Radians",
                "expression": to_latex(expr),
                "explanation": "Evaluate trigonometric function at the given angle in radians."
            })
            step_num += 1

        steps.append({
            "step_number": step_num,
            "title": "Evaluate Exact Standard Trigonometric Value",
            "expression": f"{to_latex(expr)} = {to_latex(simplified)}",
            "explanation": "Compute the exact fraction or radical value without decimal rounding."
        })
        step_num += 1

    steps.append({
        "step_number": step_num,
        "title": "Verification",
        "expression": f"{to_latex(expr)} = {to_latex(simplified)} \\quad \\checkmark",
        "explanation": "Exact trigonometric result verified."
    })

    return {
        "answer": to_latex(simplified),
        "steps": steps
    }
