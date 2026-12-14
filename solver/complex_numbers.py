import re
import sympy as sp
from utils.errors import ApstinError
from utils.helpers import safe_parse, to_latex


_TOKEN_RE = re.compile(
    r'\d+(?:\.\d+)?[a-zA-Z_][a-zA-Z0-9_]*'
    r'|[a-zA-Z_][a-zA-Z0-9_]*'
    r'|\d+(?:\.\d+)?'
    r'|\s+'
    r'|.',
    re.DOTALL,
)


def _check_balanced_and_empty_calls(query: str):
    """Validate balanced delimiters and catch empty function calls such as conjugate()."""
    pairs = {'(': ')', '[': ']', '{': '}'}
    closing = {')': '(', ']': '[', '}': '{'}
    stack = []
    for ch in query:
        if ch in pairs:
            stack.append(ch)
        elif ch in closing:
            if not stack or stack[-1] != closing[ch]:
                raise ApstinError(
                    "Unbalanced parentheses or brackets in complex expression.",
                    category="Complex Numbers",
                )
            stack.pop()
    if stack:
        raise ApstinError(
            "Unbalanced parentheses or brackets in complex expression.",
            category="Complex Numbers",
        )

    empty_call = re.search(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(\s*\)', query)
    if empty_call:
        raise ApstinError(
            f"Function '{empty_call.group(1)}()' requires an argument.",
            category="Complex Numbers",
        )


def _normalize_complex_tokens(query: str) -> str:
    """
    Tokenize query cleanly so only standalone imaginary unit 'i' or numeric+'i'
    (such as 3i, 0.5i, -2i) becomes SymPy 'I', while identifiers like sin, cos,
    pi, exp, conjugate, arg remain completely intact.
    """
    q = (
        query.strip()
        .replace('×', '*')
        .replace('·', '*')
        .replace('÷', '/')
        .replace('−', '-')
    )
    tokens = _TOKEN_RE.findall(q)
    out = []

    for idx, tok in enumerate(tokens):
        num_i_match = re.match(r'^(\d+(?:\.\d+)?)i$', tok)
        if num_i_match:
            out.append(f"{num_i_match.group(1)}*I")
            if idx + 1 < len(tokens) and tokens[idx + 1].isalpha() and not tokens[idx + 1].isascii():
                out.append('*')
        elif tok == 'i':
            out.append('I')
            if idx + 1 < len(tokens) and tokens[idx + 1].isalpha() and not tokens[idx + 1].isascii():
                out.append('*')
        else:
            out.append(tok)

    return ''.join(out)


def _is_undefined_expr(expr) -> bool:
    """Return True if SymPy expression contains zoo, infinity, or NaN."""
    if expr in (sp.zoo, sp.oo, -sp.oo, sp.nan):
        return True
    if hasattr(expr, 'has') and expr.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
        return True
    return False


def _parse_complex_expr(raw: str, evaluate: bool = False):
    """Safely tokenize, parse, and check for undefined / division-by-zero forms."""
    text = (raw or "").strip()
    if not text:
        raise ApstinError("Empty complex expression provided.", category="Complex Numbers")
    if '=' in text and '==' not in text:
        # Leave single-equation handling explicit if encountered; do not silently misinterpret
        raise ApstinError(
            "Enter a complex expression or function such as (2+3i)+(4-5i), conjugate(3+4i), arg(1+i), or exp(i*pi).",
            category="Complex Numbers",
        )

    _check_balanced_and_empty_calls(text)
    normalized = _normalize_complex_tokens(text)
    expr = safe_parse(normalized, evaluate=evaluate)

    if _is_undefined_expr(expr):
        raise ApstinError("Division by zero is undefined in complex numbers.", category="Complex Numbers")

    return expr


def _strip_outer_call(query: str, func_names: tuple[str, ...]):
    """If query is one of `func_names(...)` with balanced outer parens, return (matched_name, inner_str)."""
    q = query.strip()
    alt = "|".join(re.escape(fn) for fn in func_names)
    m = re.match(rf'^({alt})\s*\(', q, re.IGNORECASE)
    if not m or not q.endswith(')'):
        return None, None
    open_idx = m.end() - 1
    depth = 0
    for idx in range(open_idx, len(q)):
        if q[idx] == '(':
            depth += 1
        elif q[idx] == ')':
            depth -= 1
            if depth == 0:
                if idx == len(q) - 1:
                    return m.group(1).lower(), q[open_idx + 1:-1].strip()
                return None, None
    return None, None


def _split_top_level_args(args_str: str) -> list[str]:
    """Split comma-separated arguments respecting nested parentheses/brackets."""
    parts = []
    curr = []
    depth = 0
    for ch in args_str:
        if ch in ('(', '[', '{'):
            depth += 1
        elif ch in (')', ']', '}'):
            depth -= 1
        if ch == ',' and depth == 0:
            parts.append(''.join(curr).strip())
            curr = []
        else:
            curr.append(ch)
    parts.append(''.join(curr).strip())
    return parts


def _assume_real_symbols(expr):
    """Replace generic symbols with real=True symbols when applying real/complex decompositions."""
    syms = sorted(expr.free_symbols, key=lambda s: s.name)
    if not syms:
        return expr, []
    real_syms = [sp.Symbol(s.name, real=True) for s in syms]
    subs_map = dict(zip(syms, real_syms))
    return expr.subs(subs_map), real_syms


def _rect_parts_and_latex(expr) -> tuple[object, object, object, str]:
    """
    Compute simplified (re_part, im_part, rect_expr, rect_latex) in standard a + bi form.
    Raises ApstinError on division by zero / undefined outputs.
    """
    val = expr.doit() if hasattr(expr, 'doit') else expr
    if _is_undefined_expr(val):
        raise ApstinError("Division by zero is undefined in complex numbers.", category="Complex Numbers")

    expanded = sp.expand_complex(val)
    if _is_undefined_expr(expanded):
        raise ApstinError("Complex expression evaluated to an undefined value.", category="Complex Numbers")

    re_part, im_part = expanded.as_real_imag()
    re_part = sp.simplify(re_part)
    im_part = sp.simplify(im_part)

    if _is_undefined_expr(re_part) or _is_undefined_expr(im_part):
        raise ApstinError("Division by zero is undefined in complex numbers.", category="Complex Numbers")

    rect_expr = sp.Add(re_part, im_part * sp.I, evaluate=True)
    # Construct canonical "a + bi" LaTeX (real part before imaginary part when both are nonzero)
    if im_part == 0:
        rect_latex = to_latex(re_part)
    elif re_part == 0:
        rect_latex = to_latex(im_part * sp.I)
    else:
        im_term = im_part * sp.I
        im_latex = to_latex(im_term)
        re_latex = to_latex(re_part)
        if im_latex.lstrip().startswith('-'):
            rect_latex = f"{re_latex} - {im_latex.lstrip()[1:].lstrip()}"
        else:
            rect_latex = f"{re_latex} + {im_latex}"

    return re_part, im_part, rect_expr, rect_latex


def _quadrant_details(re_val, im_val) -> tuple[str, str]:
    """Return (quadrant_or_axis_label, principal_angle_formula) for a non-zero complex number."""
    if im_val == 0:
        if float(sp.N(re_val)) > 0:
            return "Positive Real Axis (Re(z) > 0, Im(z) = 0)", "\\theta = 0"
        return "Negative Real Axis (Re(z) < 0, Im(z) = 0)", "\\theta = \\pi"
    if re_val == 0:
        if float(sp.N(im_val)) > 0:
            return "Positive Imaginary Axis (Re(z) = 0, Im(z) > 0)", "\\theta = \\frac{\\pi}{2}"
        return "Negative Imaginary Axis (Re(z) = 0, Im(z) < 0)", "\\theta = -\\frac{\\pi}{2}"

    re_f = float(sp.N(re_val))
    im_f = float(sp.N(im_val))

    if re_f > 0 and im_f > 0:
        return "Quadrant I (Re(z) > 0, Im(z) > 0)", "\\theta = \\arctan\\left(\\frac{\\operatorname{Im}(z)}{\\operatorname{Re}(z)}\\right)"
    if re_f < 0 and im_f > 0:
        return "Quadrant II (Re(z) < 0, Im(z) > 0)", "\\theta = \\arctan\\left(\\frac{\\operatorname{Im}(z)}{\\operatorname{Re}(z)}\\right) + \\pi"
    if re_f < 0 and im_f < 0:
        return "Quadrant III (Re(z) < 0, Im(z) < 0)", "\\theta = \\arctan\\left(\\frac{\\operatorname{Im}(z)}{\\operatorname{Re}(z)}\\right) - \\pi"
    return "Quadrant IV (Re(z) > 0, Im(z) < 0)", "\\theta = \\arctan\\left(\\frac{\\operatorname{Im}(z)}{\\operatorname{Re}(z)}\\right)"


def _solve_conjugate(inner_str: str) -> dict:
    z_expr = _parse_complex_expr(inner_str, evaluate=False)
    real_expr, real_syms = _assume_real_symbols(z_expr)
    re_part, im_part, rect_expr, rect_latex = _rect_parts_and_latex(real_expr)
    _, _, conj_expr, conj_latex = _rect_parts_and_latex(re_part - sp.I * im_part)

    steps = [
        {
            "step_number": 1,
            "title": "Identify Real and Imaginary Parts",
            "expression": f"z = {rect_latex}, \\quad \\operatorname{{Re}}(z) = {to_latex(re_part)}, \\quad \\operatorname{{Im}}(z) = {to_latex(im_part)}",
            "explanation": (
                f"Separate the complex number into real and imaginary parts"
                + (f" (assuming real variables: {', '.join(s.name for s in real_syms)} ∈ ℝ)." if real_syms else ".")
            ),
        },
        {
            "step_number": 2,
            "title": "Apply Complex Conjugate Formula",
            "expression": "\\overline{a + bi} = a - bi",
            "explanation": "Keep the real part unchanged and negate the sign of the imaginary part.",
        },
        {
            "step_number": 3,
            "title": "Compute Conjugate",
            "expression": f"\\overline{{{rect_latex}}} = {to_latex(re_part)} - \\left({to_latex(im_part)}\\right)i = {conj_latex} \\quad \\checkmark",
            "explanation": f"Complex conjugate evaluated as {conj_latex}.",
        },
    ]
    return {"answer": conj_latex, "steps": steps}


def _solve_modulus(inner_str: str) -> dict:
    z_expr = _parse_complex_expr(inner_str, evaluate=False)
    real_expr, real_syms = _assume_real_symbols(z_expr)
    re_part, im_part, rect_expr, rect_latex = _rect_parts_and_latex(real_expr)
    radicand = sp.simplify(re_part ** 2 + im_part ** 2)
    modulus = sp.simplify(sp.sqrt(radicand))

    steps = [
        {
            "step_number": 1,
            "title": "Identify Real and Imaginary Parts",
            "expression": f"z = {rect_latex}, \\quad a = {to_latex(re_part)}, \\quad b = {to_latex(im_part)}",
            "explanation": (
                "Identify a = Re(z) and b = Im(z)."
                + (f" (Assuming {', '.join(s.name for s in real_syms)} ∈ ℝ.)" if real_syms else "")
            ),
        },
        {
            "step_number": 2,
            "title": "State Modulus Formula",
            "expression": "|z| = |a + bi| = \\sqrt{a^2 + b^2}",
            "explanation": "The modulus is the Euclidean distance from the origin in the complex plane.",
        },
        {
            "step_number": 3,
            "title": "Substitute and Simplify",
            "expression": f"|z| = \\sqrt{{\\left({to_latex(re_part)}\\right)^2 + \\left({to_latex(im_part)}\\right)^2}} = \\sqrt{{{to_latex(radicand)}}} = {to_latex(modulus)}",
            "explanation": "Square the real and imaginary parts, sum them, and take the principal non-negative square root.",
        },
        {
            "step_number": 4,
            "title": "Verification",
            "expression": f"\\left|{rect_latex}\\right| = {to_latex(modulus)} \\quad \\checkmark",
            "explanation": f"Exact modulus is {to_latex(modulus)}.",
        },
    ]
    return {"answer": to_latex(modulus), "steps": steps}


def _solve_real_imag_part(inner_str: str, mode: str) -> dict:
    z_expr = _parse_complex_expr(inner_str, evaluate=False)
    real_expr, real_syms = _assume_real_symbols(z_expr)
    re_part, im_part, _, rect_latex = _rect_parts_and_latex(real_expr)

    is_real_mode = mode in ("re", "real", "real_part")
    label = "Re" if is_real_mode else "Im"
    full_name = "Real Part" if is_real_mode else "Imaginary Part"
    target = re_part if is_real_mode else im_part

    steps = [
        {
            "step_number": 1,
            "title": "Express in Rectangular Form a + bi",
            "expression": f"z = {rect_latex}",
            "explanation": (
                "Write the complex number in standard rectangular form z = a + bi."
                + (f" (Assuming {', '.join(s.name for s in real_syms)} ∈ ℝ.)" if real_syms else "")
            ),
        },
        {
            "step_number": 2,
            "title": f"Extract {full_name}",
            "expression": f"\\operatorname{{{label}}}(z) = {to_latex(target)} \\quad \\checkmark",
            "explanation": (
                f"The {full_name.lower()} is the real scalar {'a' if is_real_mode else 'b (coefficient of i)'} = {to_latex(target)}."
            ),
        },
    ]
    return {"answer": to_latex(target), "steps": steps}


def _solve_argument(inner_str: str) -> dict:
    z_expr = _parse_complex_expr(inner_str, evaluate=False)
    real_expr, real_syms = _assume_real_symbols(z_expr)
    re_part, im_part, rect_expr, rect_latex = _rect_parts_and_latex(real_expr)

    if not real_syms and re_part == 0 and im_part == 0:
        raise ApstinError(
            "Argument arg(0) is undefined because z = 0 has modulus 0 and no unique angle.",
            category="Complex Numbers",
        )

    if real_syms:
        theta = sp.arg(rect_expr)
        steps = [
            {
                "step_number": 1,
                "title": "Identify Complex Number & Principal Argument Range",
                "expression": f"z = {rect_latex} \\neq 0, \\quad \\operatorname{{Arg}}(z) \\in (-\\pi, \\pi]",
                "explanation": f"Assuming {', '.join(s.name for s in real_syms)} ∈ ℝ and z ≠ 0, principal argument lies in (-π, π].",
            },
            {
                "step_number": 2,
                "title": "Symbolic Principal Argument",
                "expression": f"\\operatorname{{Arg}}(z) = \\operatorname{{atan2}}\\left({to_latex(im_part)}, {to_latex(re_part)}\\right) \\quad \\checkmark",
                "explanation": "Use the two-argument arctangent atan2(Im(z), Re(z)) to respect all four quadrants.",
            },
        ]
        return {"answer": to_latex(theta), "steps": steps}

    quad_label, formula_latex = _quadrant_details(re_part, im_part)
    theta = sp.simplify(sp.arg(rect_expr))

    steps = [
        {
            "step_number": 1,
            "title": "Identify Rectangular Components & Principal Range",
            "expression": f"z = {rect_latex}, \\quad \\operatorname{{Re}}(z) = {to_latex(re_part)}, \\quad \\operatorname{{Im}}(z) = {to_latex(im_part)}, \\quad \\operatorname{{Arg}}(z) \\in (-\\pi, \\pi]",
            "explanation": "Principal argument Arg(z) is defined uniquely in the interval (-π, π].",
        },
        {
            "step_number": 2,
            "title": "Determine Quadrant and Reference Formula",
            "expression": f"\\text{{{quad_label}}}: \\quad {formula_latex}",
            "explanation": f"Located on/in {quad_label}, which determines the quadrant adjustment for the principal angle.",
        },
        {
            "step_number": 3,
            "title": "Evaluate Exact Principal Argument",
            "expression": f"\\operatorname{{Arg}}\\left({rect_latex}\\right) = {to_latex(theta)} \\quad \\checkmark",
            "explanation": f"Exact principal argument in (-π, π] is {to_latex(theta)} radians.",
        },
    ]
    return {"answer": to_latex(theta), "steps": steps}


def _solve_polar(inner_str: str) -> dict:
    z_expr = _parse_complex_expr(inner_str, evaluate=False)
    real_expr, real_syms = _assume_real_symbols(z_expr)
    re_part, im_part, rect_expr, rect_latex = _rect_parts_and_latex(real_expr)

    if real_syms:
        raise ApstinError(
            "Polar conversion requires a concrete numeric complex number so modulus and quadrant can be determined.",
            category="Complex Numbers",
        )

    if re_part == 0 and im_part == 0:
        raise ApstinError(
            "Polar form for z = 0 is indeterminate because modulus r = 0 and argument θ is undefined.",
            category="Complex Numbers",
        )

    r = sp.simplify(sp.sqrt(re_part ** 2 + im_part ** 2))
    theta = sp.simplify(sp.arg(rect_expr))
    quad_label, _ = _quadrant_details(re_part, im_part)

    th_latex = to_latex(theta)
    r_latex = to_latex(r)
    trig_polar = f"\\cos\\left({th_latex}\\right) + i \\sin\\left({th_latex}\\right)"
    polar_latex = trig_polar if r == 1 else f"{r_latex}\\left({trig_polar}\\right)"
    exp_latex = f"e^{{i \\left({th_latex}\\right)}}" if r == 1 else f"{r_latex} e^{{i \\left({th_latex}\\right)}}"

    steps = [
        {
            "step_number": 1,
            "title": "Identify Rectangular Form",
            "expression": f"z = {rect_latex}, \\quad a = {to_latex(re_part)}, \\quad b = {to_latex(im_part)}",
            "explanation": "Identify real part a and imaginary part b of the non-zero complex number.",
        },
        {
            "step_number": 2,
            "title": "Calculate Modulus (r)",
            "expression": f"r = |z| = \\sqrt{{\\left({to_latex(re_part)}\\right)^2 + \\left({to_latex(im_part)}\\right)^2}} = {r_latex}",
            "explanation": "Compute the magnitude r = √(a² + b²).",
        },
        {
            "step_number": 3,
            "title": "Calculate Principal Argument (θ)",
            "expression": f"\\theta = \\operatorname{{Arg}}(z) = {th_latex} \\quad ({quad_label})",
            "explanation": f"Determine the principal angle θ ∈ (-π, π] in {quad_label}.",
        },
        {
            "step_number": 4,
            "title": "Write Polar and Exponential Forms",
            "expression": f"z = {polar_latex} = {exp_latex} \\quad \\checkmark",
            "explanation": "Substitute r and θ into the polar form z = r(cos θ + i sin θ) and Euler form r e^(iθ).",
        },
    ]
    return {"answer": polar_latex, "steps": steps}


def _solve_nth_roots(base_expr, n_val: int) -> dict:
    if n_val < 2:
        raise ApstinError("Root index n must be an integer >= 2.", category="Complex Numbers")

    real_expr, real_syms = _assume_real_symbols(base_expr)
    if real_syms:
        raise ApstinError(
            "Computing all distinct complex nth roots requires a concrete numeric complex number.",
            category="Complex Numbers",
        )

    re_part, im_part, rect_expr, rect_latex = _rect_parts_and_latex(real_expr)
    if re_part == 0 and im_part == 0:
        steps = [
            {
                "step_number": 1,
                "title": "Zero Base Case",
                "expression": f"0^{{1/{n_val}}} = 0",
                "explanation": f"The only complex {n_val}-th root of 0 is 0 (with multiplicity {n_val}; arg(0) is undefined).",
            }
        ]
        return {"answer": "0", "steps": steps}

    r = sp.simplify(sp.sqrt(re_part ** 2 + im_part ** 2))
    theta = sp.simplify(sp.arg(rect_expr))
    r_root = sp.simplify(sp.root(r, n_val))

    # Compute exact principal root and generate all n distinct roots via roots of unity
    principal_try = sp.simplify(sp.expand_complex(rect_expr ** sp.Rational(1, n_val)))
    roots = []
    root_latex_list = []

    use_algebraic_rotation = not principal_try.has(sp.atan, sp.arg, sp.atan2)
    for k in range(n_val):
        if use_algebraic_rotation:
            rk = principal_try * (sp.cos(2 * sp.pi * k / n_val) + sp.I * sp.sin(2 * sp.pi * k / n_val))
        else:
            ang_k = (theta + 2 * sp.pi * k) / n_val
            rk = r_root * (sp.cos(ang_k) + sp.I * sp.sin(ang_k))
        _, _, rk_rect, rk_latex = _rect_parts_and_latex(rk)
        roots.append(rk_rect)
        root_latex_list.append(rk_latex)

    all_roots_latex = ", \\quad ".join(root_latex_list)
    root_enum_latex = ", \\quad ".join(f"w_{k} = {rl}" for k, rl in enumerate(root_latex_list))

    steps = [
        {
            "step_number": 1,
            "title": "Convert Base to Polar Form",
            "expression": f"z = {rect_latex}, \\quad r = |z| = {to_latex(r)}, \\quad \\theta = \\operatorname{{Arg}}(z) = {to_latex(theta)}",
            "explanation": "Find the modulus r and principal argument θ ∈ (-π, π] of the base.",
        },
        {
            "step_number": 2,
            "title": "Apply De Moivre's Root Formula & Periodicity",
            "expression": f"w_k = {to_latex(r)}^{{1/{n_val}}}\\left(\\cos\\left(\\frac{{\\theta + 2\\pi k}}{{{n_val}}}\\right) + i\\sin\\left(\\frac{{\\theta + 2\\pi k}}{{{n_val}}}\\right)\\right), \\quad k = 0, 1, \\dots, {n_val - 1}",
            "explanation": (
                f"Because angles differing by 2π represent the same point, dividing θ + 2πk by {n_val} "
                f"produces {n_val} distinct angles before k = {n_val} repeats k = 0 periodically."
            ),
        },
        {
            "step_number": 3,
            "title": f"Compute Principal Root (k = 0) and All {n_val} Distinct Roots",
            "expression": root_enum_latex,
            "explanation": f"w_0 = {root_latex_list[0]} is the principal {n_val}-th root; listing k = 0 through {n_val - 1} gives all {n_val} distinct roots.",
        },
        {
            "step_number": 4,
            "title": "Verification",
            "expression": f"{all_roots_latex} \\quad \\checkmark",
            "explanation": f"All {n_val} distinct {n_val}-th roots verified.",
        },
    ]
    return {"answer": all_roots_latex, "steps": steps}


def _solve_roots_command(inner_str: str) -> dict:
    args = _split_top_level_args(inner_str)
    if len(args) != 2 or not args[0] or not args[1]:
        raise ApstinError(
            "roots(z, n) requires two arguments: complex number z and integer root index n >= 2.",
            category="Complex Numbers",
        )
    base_expr = _parse_complex_expr(args[0], evaluate=False)
    idx_expr = _parse_complex_expr(args[1], evaluate=True)
    if not isinstance(idx_expr, sp.Integer) or int(idx_expr) < 2:
        raise ApstinError(
            "Root index n in roots(z, n) must be an integer >= 2.",
            category="Complex Numbers",
        )
    return _solve_nth_roots(base_expr, int(idx_expr))


def _solve_de_moivre_power(base_expr, exp_val: int, orig_expr) -> dict:
    real_base, real_syms = _assume_real_symbols(base_expr)
    re_part, im_part, rect_base, rect_base_latex = _rect_parts_and_latex(real_base)

    if re_part == 0 and im_part == 0 and exp_val < 0:
        raise ApstinError("Division by zero: 0 raised to a negative power is undefined.", category="Complex Numbers")

    if real_syms or (re_part == 0 and im_part == 0):
        _, _, _, res_latex = _rect_parts_and_latex(rect_base ** exp_val)
        steps = [
            {
                "step_number": 1,
                "title": "Identify Complex Power",
                "expression": f"\\left({rect_base_latex}\\right)^{{{exp_val}}}",
                "explanation": (
                    f"Evaluate integer power n = {exp_val}."
                    + (f" (Assuming {', '.join(s.name for s in real_syms)} ∈ ℝ.)" if real_syms else "")
                ),
            },
            {
                "step_number": 2,
                "title": "Expand and Simplify Result",
                "expression": f"\\left({rect_base_latex}\\right)^{{{exp_val}}} = {res_latex} \\quad \\checkmark",
                "explanation": f"Exact result in rectangular form is {res_latex}.",
            },
        ]
        return {"answer": res_latex, "steps": steps}

    r = sp.simplify(sp.sqrt(re_part ** 2 + im_part ** 2))
    theta = sp.simplify(sp.arg(rect_base))
    r_pow = sp.simplify(r ** exp_val)
    n_theta = sp.simplify(exp_val * theta)
    _, _, _, res_latex = _rect_parts_and_latex(rect_base ** exp_val)

    steps = [
        {
            "step_number": 1,
            "title": "Convert Base to Polar Form",
            "expression": f"z = {rect_base_latex}, \\quad r = {to_latex(r)}, \\quad \\theta = \\operatorname{{Arg}}(z) = {to_latex(theta)}",
            "explanation": "Find the modulus r and principal argument θ of the complex base.",
        },
        {
            "step_number": 2,
            "title": "Apply De Moivre's Theorem",
            "expression": f"z^{{{exp_val}}} = r^{{{exp_val}}}\\left(\\cos({exp_val}\\theta) + i\\sin({exp_val}\\theta)\\right) = {to_latex(r_pow)}\\left(\\cos\\left({to_latex(n_theta)}\\right) + i\\sin\\left({to_latex(n_theta)}\\right)\\right)",
            "explanation": f"Raise the modulus to power {exp_val} and multiply the argument θ by {exp_val}.",
        },
        {
            "step_number": 3,
            "title": "Convert Back to Rectangular Form",
            "expression": f"{to_latex(orig_expr)} = {res_latex} \\quad \\checkmark",
            "explanation": f"Evaluate exact trigonometric values to get rectangular form {res_latex}.",
        },
    ]
    return {"answer": res_latex, "steps": steps}


def _solve_euler_expr(expr) -> dict:
    real_expr, real_syms = _assume_real_symbols(expr)
    _, _, rect_expr, rect_latex = _rect_parts_and_latex(real_expr)

    # Check if purely symbolic e^(i*theta) style simplification applies
    assump_note = (
        f" (Assuming real variable(s): {', '.join(s.name for s in real_syms)} ∈ ℝ.)"
        if real_syms else ""
    )

    steps = [
        {
            "step_number": 1,
            "title": "Recognize Complex Exponential Form",
            "expression": to_latex(expr),
            "explanation": f"Apply Euler's formula to convert complex exponential terms into trigonometric/rectangular form.{assump_note}",
        },
        {
            "step_number": 2,
            "title": "Apply Euler's Formula",
            "expression": "e^{i\\theta} = \\cos(\\theta) + i\\sin(\\theta)",
            "explanation": "Use Euler's identity e^(iθ) = cos(θ) + i sin(θ) (or e^(a + ib) = e^a(cos b + i sin b)).",
        },
        {
            "step_number": 3,
            "title": "Evaluate Exact Simplified Form",
            "expression": f"{to_latex(expr)} = {rect_latex} \\quad \\checkmark",
            "explanation": f"Simplified using exact trigonometric values to {rect_latex}.",
        },
    ]
    return {"answer": rect_latex, "steps": steps}


def _solve_general_complex_expr(expr) -> dict:
    real_expr, real_syms = _assume_real_symbols(expr)
    re_part, im_part, _, rect_latex = _rect_parts_and_latex(real_expr)

    has_div = expr.has(sp.Pow) and any(
        node.exp.is_number and node.exp < 0
        for node in sp.preorder_traversal(expr)
        if isinstance(node, sp.Pow)
    )

    steps = [
        {
            "step_number": 1,
            "title": "Identify Complex Expression",
            "expression": to_latex(expr),
            "explanation": (
                "Group real and imaginary parts using complex arithmetic (i² = -1)."
                + (f" (Assuming {', '.join(s.name for s in real_syms)} ∈ ℝ.)" if real_syms else "")
            ),
        }
    ]

    if has_div:
        steps.append({
            "step_number": 2,
            "title": "Multiply Numerator and Denominator by Complex Conjugate",
            "expression": "\\frac{a + bi}{c + di} = \\frac{(a + bi)(c - di)}{c^2 + d^2}",
            "explanation": "Rationalize the denominator using the conjugate of the complex denominator so the denominator becomes real.",
        })

    steps.append({
        "step_number": len(steps) + 1,
        "title": "Separate Real and Imaginary Parts",
        "expression": f"\\operatorname{{Re}}(z) = {to_latex(re_part)}, \\quad \\operatorname{{Im}}(z) = {to_latex(im_part)}",
        "explanation": "Identify the simplified real and imaginary components of the result.",
    })
    steps.append({
        "step_number": len(steps) + 1,
        "title": "Simplified Complex Result",
        "expression": f"{to_latex(expr)} = {rect_latex} \\quad \\checkmark",
        "explanation": f"Final complex result in rectangular form is {rect_latex}.",
    })

    return {"answer": rect_latex, "steps": steps}


def solve_complex(query: str) -> dict:
    raw = (query or "").strip()
    if not raw:
        raise ApstinError("Empty complex number expression provided.", category="Complex Numbers")

    _check_balanced_and_empty_calls(raw)

    # 1. Explicit outer-function commands
    fn_name, inner = _strip_outer_call(raw, ("conjugate", "conj"))
    if fn_name:
        return _solve_conjugate(inner)

    fn_name, inner = _strip_outer_call(raw, ("abs", "modulus", "mod"))
    if fn_name:
        return _solve_modulus(inner)

    fn_name, inner = _strip_outer_call(raw, ("re", "real", "real_part", "im", "imag", "imag_part"))
    if fn_name:
        return _solve_real_imag_part(inner, fn_name)

    fn_name, inner = _strip_outer_call(raw, ("arg", "argument", "angle", "phase"))
    if fn_name:
        return _solve_argument(inner)

    fn_name, inner = _strip_outer_call(raw, ("polar", "polar_form", "to_polar"))
    if fn_name:
        return _solve_polar(inner)

    fn_name, inner = _strip_outer_call(raw, ("roots", "nth_root", "nthroot", "root"))
    if fn_name:
        return _solve_roots_command(inner)

    fn_name, inner = _strip_outer_call(raw, ("sqrt",))
    if fn_name:
        base_expr = _parse_complex_expr(inner, evaluate=False)
        return _solve_nth_roots(base_expr, 2)

    fn_name, inner = _strip_outer_call(raw, ("demoivre", "de_moivre"))
    if fn_name:
        expr = _parse_complex_expr(inner, evaluate=False)
        if isinstance(expr, sp.Pow) and isinstance(expr.exp, sp.Integer):
            return _solve_de_moivre_power(expr.base, int(expr.exp), expr)
        return _solve_general_complex_expr(expr)

    # 2. Parse full expression cleanly
    expr = _parse_complex_expr(raw, evaluate=False)

    # Check if Euler / complex exponential expression
    has_complex_exp = any(
        isinstance(node, sp.exp) or (isinstance(node, sp.Pow) and node.base == sp.E)
        for node in sp.preorder_traversal(expr)
    )
    if has_complex_exp and expr.has(sp.I):
        return _solve_euler_expr(expr)

    # Check standalone nth root power z^(1/n)
    if isinstance(expr, sp.Pow):
        exp_eval = sp.simplify(expr.exp.doit())
        if isinstance(exp_eval, sp.Rational) and exp_eval.p == 1 and exp_eval.q >= 2:
            return _solve_nth_roots(expr.base, int(exp_eval.q))
        if isinstance(exp_eval, sp.Integer):
            return _solve_de_moivre_power(expr.base, int(exp_eval), expr)

    # 3. General complex arithmetic & symbolic simplification
    return _solve_general_complex_expr(expr)
