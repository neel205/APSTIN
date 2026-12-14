import math
import re
import sympy as sp
from utils.errors import ApstinError
from utils.helpers import safe_parse


def _split_top_level_args(args_str: str) -> list[str]:
    """Split comma-separated arguments while respecting nested parentheses/brackets."""
    parts = []
    curr = []
    depth = 0
    for ch in args_str:
        if ch in ('(', '[', '{'):
            depth += 1
        elif ch in (')', ']', '}'):
            depth -= 1
        if ch == ',' and depth == 0:
            item = ''.join(curr).strip()
            if item:
                parts.append(item)
            curr = []
        else:
            curr.append(ch)
    tail = ''.join(curr).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_int_arg(raw: str, label: str = "input") -> int:
    """Strictly parse an expression into an exact Python int, rejecting floats/symbols."""
    text = (raw or "").strip()
    if not text:
        raise ApstinError(f"Missing integer value for {label}.", category="Number Theory")

    # Quick direct integer match (supports large integers cleanly)
    if re.fullmatch(r'[+-]?\d+', text):
        return int(text)

    try:
        expr = safe_parse(text, evaluate=True)
    except ApstinError:
        raise ApstinError(f"Invalid integer expression for {label}: '{text}'.", category="Number Theory")

    if isinstance(expr, sp.Integer):
        return int(expr)

    raise ApstinError(
        f"Number Theory operations require exact integer values; got '{text}' for {label}.",
        category="Number Theory"
    )


def _extract_func_call(query: str):
    """Extract (func_name_lower, [arg_strings]) if query is a single outer function call."""
    m = re.match(r'^([a-zA-Z_][a-zA-Z0-9_]*)\s*\((.*)\)$', query.strip(), re.DOTALL)
    if not m:
        return None, []
    inner = m.group(2).strip()
    if not inner:
        return m.group(1).lower(), []
    return m.group(1).lower(), _split_top_level_args(inner)


def _extended_gcd(a: int, b: int):
    """Return (g, x, y) such that a*x + b*y = g = gcd(a, b)."""
    if b == 0:
        return abs(a), (1 if a >= 0 else -1), 0
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        q = old_r // r
        old_r, r = r, old_r - q * r
        old_s, s = s, old_s - q * s
        old_t, t = t, old_t - q * t
    if old_r < 0:
        return -old_r, -old_s, -old_t
    return old_r, old_s, old_t


def _solve_gcd(args: list[str]) -> dict:
    if len(args) < 2:
        raise ApstinError("gcd requires at least two integer arguments, e.g. gcd(48, 18).", category="Number Theory")

    nums = [_parse_int_arg(arg, f"argument {idx + 1}") for idx, arg in enumerate(args)]
    steps = []
    step_num = 1

    args_latex = ", ".join(str(n) for n in nums)
    steps.append({
        "step_number": step_num,
        "title": "Identify Input Integers",
        "expression": f"\\text{{gcd}}({args_latex})",
        "explanation": "Find the greatest positive integer that divides all given integers without remainder."
    })
    step_num += 1

    def _gcd_two_steps(a: int, b: int) -> int:
        nonlocal step_num
        abs_a, abs_b = abs(a), abs(b)
        if a < 0 or b < 0:
            steps.append({
                "step_number": step_num,
                "title": "Normalize Signs",
                "expression": f"\\text{{gcd}}({a}, {b}) = \\text{{gcd}}({abs_a}, {abs_b})",
                "explanation": "Greatest common divisor depends only on absolute values."
            })
            step_num += 1

        if abs_a == 0 and abs_b == 0:
            steps.append({
                "step_number": step_num,
                "title": "Zero Pair Case",
                "expression": "\\text{gcd}(0, 0) = 0",
                "explanation": "By convention, gcd(0, 0) is defined as 0."
            })
            step_num += 1
            return 0

        if abs_a == 0 or abs_b == 0:
            res_zero = max(abs_a, abs_b)
            steps.append({
                "step_number": step_num,
                "title": "Identity with Zero",
                "expression": f"\\text{{gcd}}({abs_a}, {abs_b}) = {res_zero}",
                "explanation": "Every non-zero integer divides 0, so gcd(n, 0) = |n|."
            })
            step_num += 1
            return res_zero

        x, y = max(abs_a, abs_b), min(abs_a, abs_b)
        steps.append({
            "step_number": step_num,
            "title": "Apply the Euclidean Algorithm",
            "expression": f"\\text{{Divide }} {x} \\text{{ by }} {y} \\text{{ repeatedly until remainder is }} 0",
            "explanation": "Use gcd(x, y) = gcd(y, x mod y) at each step."
        })
        step_num += 1

        while y != 0:
            q, r = divmod(x, y)
            steps.append({
                "step_number": step_num,
                "title": "Euclidean Division Step",
                "expression": f"{x} = {q} \\times {y} + {r}",
                "explanation": (
                    f"Remainder is {r}, so continue with gcd({y}, {r})."
                    if r != 0 else
                    f"Remainder is 0; the last non-zero divisor {y} is the GCD."
                )
            })
            step_num += 1
            x, y = y, r

        return x

    running = nums[0]
    for nxt in nums[1:]:
        running = _gcd_two_steps(running, nxt)

    exact_gcd = int(sp.gcd(*nums))
    steps.append({
        "step_number": step_num,
        "title": "Verification",
        "expression": f"\\text{{gcd}}({args_latex}) = {exact_gcd} \\quad \\checkmark",
        "explanation": f"Verified greatest common divisor is {exact_gcd}."
    })

    return {"answer": str(exact_gcd), "steps": steps}


def _solve_lcm(args: list[str]) -> dict:
    if len(args) < 2:
        raise ApstinError("lcm requires at least two integer arguments, e.g. lcm(12, 18).", category="Number Theory")

    nums = [_parse_int_arg(arg, f"argument {idx + 1}") for idx, arg in enumerate(args)]
    steps = []
    step_num = 1
    args_latex = ", ".join(str(n) for n in nums)

    steps.append({
        "step_number": step_num,
        "title": "Identify Input Integers",
        "expression": f"\\text{{lcm}}({args_latex})",
        "explanation": "Find the smallest positive integer divisible by all given integers."
    })
    step_num += 1

    if any(n == 0 for n in nums):
        steps.append({
            "step_number": step_num,
            "title": "Zero Multiple Rule",
            "expression": f"\\text{{lcm}}({args_latex}) = 0 \\quad \\checkmark",
            "explanation": "If any input is 0, the least common multiple is 0."
        })
        return {"answer": "0", "steps": steps}

    steps.append({
        "step_number": step_num,
        "title": "State LCM Formula via GCD",
        "expression": "\\text{lcm}(a, b) = \\frac{|a \\times b|}{\\text{gcd}(a, b)}",
        "explanation": "Relate the least common multiple to the greatest common divisor."
    })
    step_num += 1

    running = abs(nums[0])
    for nxt in nums[1:]:
        abs_nxt = abs(nxt)
        g = int(sp.gcd(running, abs_nxt))
        prod = running * abs_nxt
        new_lcm = prod // g
        steps.append({
            "step_number": step_num,
            "title": f"Compute GCD of {running} and {abs_nxt}",
            "expression": f"\\text{{gcd}}({running}, {abs_nxt}) = {g}",
            "explanation": f"Greatest common divisor of {running} and {abs_nxt} is {g}."
        })
        step_num += 1

        steps.append({
            "step_number": step_num,
            "title": "Substitute into LCM Formula",
            "expression": f"\\text{{lcm}}({running}, {abs_nxt}) = \\frac{{{running} \\times {abs_nxt}}}{{{g}}} = \\frac{{{prod}}}{{{g}}} = {new_lcm}",
            "explanation": f"Divide the product {prod} by GCD {g}."
        })
        step_num += 1
        running = new_lcm

    exact_lcm = int(sp.ilcm(*[abs(n) for n in nums]))
    steps.append({
        "step_number": step_num,
        "title": "Verification",
        "expression": f"\\text{{lcm}}({args_latex}) = {exact_lcm} \\quad \\checkmark",
        "explanation": f"Verified {exact_lcm} is divisible by all inputs."
    })

    return {"answer": str(exact_lcm), "steps": steps}


def _format_factorization_latex(factors: dict[int, int]) -> str:
    terms = []
    for prime_base in sorted(factors.keys()):
        exp = factors[prime_base]
        if exp == 1:
            terms.append(str(prime_base))
        else:
            terms.append(f"{prime_base}^{{{exp}}}")
    return " \\times ".join(terms)


def _solve_factorint(args: list[str]) -> dict:
    if len(args) != 1:
        raise ApstinError("factorint requires exactly one integer argument, e.g. factorint(60).", category="Number Theory")

    n = _parse_int_arg(args[0], "n")
    if n <= 1:
        raise ApstinError(
            "Prime factorization is defined for integers greater than 1.",
            category="Number Theory"
        )

    factors = sp.factorint(n)
    steps = []
    step_num = 1

    steps.append({
        "step_number": step_num,
        "title": "Identify Target Integer",
        "expression": f"n = {n}",
        "explanation": f"Decompose {n} into a product of prime numbers."
    })
    step_num += 1

    remaining = n
    for p in sorted(factors.keys()):
        exp = factors[p]
        for _ in range(exp):
            quotient = remaining // p
            steps.append({
                "step_number": step_num,
                "title": f"Divide by Prime Factor {p}",
                "expression": f"\\frac{{{remaining}}}{{{p}}} = {quotient}",
                "explanation": f"{p} divides {remaining} evenly, leaving {quotient}."
            })
            step_num += 1
            remaining = quotient

    factor_latex = _format_factorization_latex(factors)
    steps.append({
        "step_number": step_num,
        "title": "Group Repeated Prime Factors",
        "expression": f"{n} = {factor_latex}",
        "explanation": "Write repeated prime factors using exponents."
    })
    step_num += 1

    steps.append({
        "step_number": step_num,
        "title": "Verification",
        "expression": f"{factor_latex} = {n} \\quad \\checkmark",
        "explanation": "Multiplying all prime powers reproduces the original integer."
    })

    return {"answer": factor_latex, "steps": steps}


def _solve_isprime(args: list[str]) -> dict:
    if len(args) != 1:
        raise ApstinError("isprime requires exactly one integer argument, e.g. isprime(97).", category="Number Theory")

    n = _parse_int_arg(args[0], "n")
    steps = []

    steps.append({
        "step_number": 1,
        "title": "Identify Integer to Test",
        "expression": f"n = {n}",
        "explanation": "A prime number is an integer greater than 1 with only two positive divisors: 1 and itself."
    })

    if n <= 1:
        steps.append({
            "step_number": 2,
            "title": "Check Prime Definition Lower Bound",
            "expression": f"{n} \\le 1 \\implies \\text{{False}}",
            "explanation": f"Since {n} is less than 2, it is not prime by definition."
        })
        return {"answer": "\\text{False}", "steps": steps}

    prime_flag = bool(sp.isprime(n))
    limit = math.isqrt(n)

    if prime_flag:
        steps.append({
            "step_number": 2,
            "title": "Determine Trial Division Bound",
            "expression": f"\\sqrt{{{n}}} \\approx {math.sqrt(n):.2f} \\implies \\text{{check primes }} \\le {limit}",
            "explanation": f"Check whether any prime less than or equal to {limit} divides {n}."
        })
        small_primes = list(sp.primerange(2, min(limit + 1, 50)))
        if small_primes:
            primes_str = ", ".join(str(p) for p in small_primes)
            steps.append({
                "step_number": 3,
                "title": "Test Prime Divisors",
                "expression": f"\\text{{None of }} [{primes_str}] \\text{{ divide }} {n}",
                "explanation": f"No prime up to {limit} divides {n} with remainder 0."
            })
        else:
            steps.append({
                "step_number": 3,
                "title": "Primality Verification",
                "expression": f"\\text{{isprime}}({n}) = \\text{{True}}",
                "explanation": f"{n} has no nontrivial divisors."
            })
        steps.append({
            "step_number": len(steps) + 1,
            "title": "Conclusion",
            "expression": f"{n} \\text{{ is prime}} \\implies \\text{{True}} \\quad \\checkmark",
            "explanation": f"{n} is a prime number."
        })
        return {"answer": "\\text{True}", "steps": steps}

    # Composite number: show smallest prime divisor
    factors = sp.factorint(n)
    smallest_p = min(factors.keys())
    other = n // smallest_p
    steps.append({
        "step_number": 2,
        "title": "Find a Nontrivial Divisor",
        "expression": f"\\frac{{{n}}}{{{smallest_p}}} = {other} \\quad ({smallest_p} \\times {other} = {n})",
        "explanation": f"{smallest_p} divides {n} evenly with quotient {other}."
    })
    steps.append({
        "step_number": 3,
        "title": "Conclusion",
        "expression": f"{n} \\text{{ is composite}} \\implies \\text{{False}} \\quad \\checkmark",
        "explanation": f"Because {n} has divisor {smallest_p} (1 < {smallest_p} < {n}), it is not prime."
    })
    return {"answer": "\\text{False}", "steps": steps}


def _solve_prime(args: list[str]) -> dict:
    if len(args) != 1:
        raise ApstinError("prime requires exactly one positive integer index, e.g. prime(5).", category="Number Theory")

    n = _parse_int_arg(args[0], "n")
    if n <= 0:
        raise ApstinError("The prime index n must be a positive integer (n >= 1).", category="Number Theory")
    if n > 100000:
        raise ApstinError("Prime index n is too large; please use n <= 100000.", category="Number Theory")

    nth_prime = int(sp.prime(n))
    steps = [
        {
            "step_number": 1,
            "title": "Identify Prime Index",
            "expression": f"n = {n}",
            "explanation": f"Find the {n}th prime number in ascending order (starting from p_1 = 2)."
        }
    ]

    if n <= 15:
        seq = [str(int(sp.prime(k))) for k in range(1, n + 1)]
        steps.append({
            "step_number": 2,
            "title": "Enumerate Primes in Sequence",
            "expression": ", ".join(seq),
            "explanation": f"List the first {n} prime numbers sequentially."
        })
    else:
        steps.append({
            "step_number": 2,
            "title": "Compute nth Prime",
            "expression": f"p_{{{n}}} = {nth_prime}",
            "explanation": f"Locate the {n}th prime number using prime enumeration."
        })

    steps.append({
        "step_number": 3,
        "title": "Verification",
        "expression": f"p_{{{n}}} = {nth_prime} \\quad \\checkmark",
        "explanation": f"Verified that {nth_prime} is the {n}th prime number."
    })

    return {"answer": str(nth_prime), "steps": steps}


def _solve_divisors(args: list[str]) -> dict:
    if len(args) != 1:
        raise ApstinError("divisors requires exactly one non-zero integer argument, e.g. divisors(12).", category="Number Theory")

    n = _parse_int_arg(args[0], "n")
    if n == 0:
        raise ApstinError("0 has infinitely many divisors; please provide a non-zero integer.", category="Number Theory")

    abs_n = abs(n)
    if abs_n > 10**12:
        raise ApstinError("Input integer is too large to enumerate all divisors.", category="Number Theory")

    divs = [int(d) for d in sp.divisors(abs_n)]
    steps = []
    step_num = 1

    steps.append({
        "step_number": step_num,
        "title": "Identify Target Integer",
        "expression": f"n = {n}" + (f" \\implies |n| = {abs_n}" if n < 0 else ""),
        "explanation": "Find all positive integers d such that n is divisible by d."
    })
    step_num += 1

    if abs_n > 1:
        factors = sp.factorint(abs_n)
        factor_latex = _format_factorization_latex(factors)
        count_expr = " \\times ".join(f"({exp} + 1)" for exp in factors.values())
        steps.append({
            "step_number": step_num,
            "title": "Use Prime Factorization & Divisor Count Formula",
            "expression": f"{abs_n} = {factor_latex}, \\quad \\tau({abs_n}) = {count_expr} = {len(divs)}",
            "explanation": f"Total number of positive divisors is {len(divs)}."
        })
        step_num += 1

    divs_str = "[" + ", ".join(str(d) for d in divs) + "]"
    steps.append({
        "step_number": step_num,
        "title": "List Positive Divisors in Ascending Order",
        "expression": f"\\text{{divisors}}({n}) = {divs_str} \\quad \\checkmark",
        "explanation": f"All {len(divs)} positive divisors sorted from smallest to largest."
    })

    return {"answer": divs_str, "steps": steps}


def _solve_totient(args: list[str]) -> dict:
    if len(args) != 1:
        raise ApstinError("totient requires exactly one positive integer argument, e.g. totient(9).", category="Number Theory")

    n = _parse_int_arg(args[0], "n")
    if n <= 0:
        raise ApstinError("Euler's totient function is defined only for positive integers (n >= 1).", category="Number Theory")

    phi = int(sp.totient(n))
    steps = [
        {
            "step_number": 1,
            "title": "Identify Input Integer",
            "expression": f"n = {n}",
            "explanation": "Euler's totient φ(n) counts integers from 1 to n that are coprime to n."
        }
    ]

    if n == 1:
        steps.append({
            "step_number": 2,
            "title": "Base Case n = 1",
            "expression": "\\phi(1) = 1 \\quad \\checkmark",
            "explanation": "Since gcd(1, 1) = 1, there is 1 integer coprime to 1."
        })
        return {"answer": "1", "steps": steps}

    factors = sp.factorint(n)
    factor_latex = _format_factorization_latex(factors)
    steps.append({
        "step_number": 2,
        "title": "Find Prime Factorization",
        "expression": f"{n} = {factor_latex}",
        "explanation": "Factorize n into distinct prime powers."
    })

    product_terms = " \\cdot ".join(f"\\left(1 - \\frac{{1}}{{{p}}}\\right)" for p in sorted(factors.keys()))
    steps.append({
        "step_number": 3,
        "title": "Apply Euler's Totient Formula",
        "expression": f"\\phi({n}) = {n} \\cdot {product_terms}",
        "explanation": "Multiply n by (1 - 1/p) for each distinct prime factor p of n."
    })

    power_terms = " \\times ".join(
        f"{p}^{{{e - 1}}}({p} - 1)" if e > 1 else f"({p} - 1)"
        for p, e in sorted(factors.items())
    )
    steps.append({
        "step_number": 4,
        "title": "Evaluate Totient Value",
        "expression": f"\\phi({n}) = {power_terms} = {phi} \\quad \\checkmark",
        "explanation": f"Exactly {phi} integers in {{1, ..., {n}}} are coprime to {n}."
    })

    return {"answer": str(phi), "steps": steps}


def _solve_mod(args: list[str]) -> dict:
    if len(args) != 2:
        raise ApstinError("Mod requires exactly two integer arguments, e.g. Mod(17, 5).", category="Number Theory")

    a = _parse_int_arg(args[0], "dividend")
    b = _parse_int_arg(args[1], "modulus")
    if b == 0:
        raise ApstinError("Modulo divisor cannot be zero.", category="Number Theory")

    rem = int(sp.Mod(a, b))
    q = (a - rem) // b

    steps = [
        {
            "step_number": 1,
            "title": "Identify Dividend and Modulus",
            "expression": f"{a} \\text{{ mod }} {b}",
            "explanation": f"Compute the remainder when {a} is divided by {b}."
        },
        {
            "step_number": 2,
            "title": "Perform Integer Division",
            "expression": f"{a} = ({q}) \\times {b} + {rem}",
            "explanation": f"Quotient is {q} and remainder is {rem}."
        },
        {
            "step_number": 3,
            "title": "Verification",
            "expression": f"{a} \\equiv {rem} \\text{{ (mod }} {b}\\text{{)}} \\quad \\checkmark",
            "explanation": f"Verified remainder is {rem}."
        }
    ]

    return {"answer": str(rem), "steps": steps}


def _solve_modular_inverse(a_raw: str, m_raw: str) -> dict:
    a = _parse_int_arg(a_raw, "value a")
    m = _parse_int_arg(m_raw, "modulus m")

    if m <= 1:
        raise ApstinError("Modulus m must be an integer greater than 1 for modular inverse.", category="Number Theory")

    steps = [
        {
            "step_number": 1,
            "title": "State Modular Inverse Condition",
            "expression": f"{a} \\cdot x \\equiv 1 \\text{{ (mod }} {m}\\text{{)}}",
            "explanation": f"A modular inverse exists if and only if gcd({a}, {m}) = 1."
        }
    ]

    g, x_coeff, _ = _extended_gcd(a, m)
    steps.append({
        "step_number": 2,
        "title": "Compute Greatest Common Divisor",
        "expression": f"\\text{{gcd}}({a}, {m}) = {g}",
        "explanation": (
            f"Since gcd({a}, {m}) = 1, {a} and {m} are coprime so the modular inverse exists."
            if g == 1 else
            f"Since gcd({a}, {m}) = {g} ≠ 1, {a} and {m} are not coprime."
        )
    })

    if g != 1:
        steps.append({
            "step_number": 3,
            "title": "Explain Non-Existence",
            "expression": f"\\text{{No integer }} x \\text{{ satisfies }} {a}x \\equiv 1 \\text{{ (mod }} {m}\\text{{)}}",
            "explanation": (
                f"Every multiple of {a} modulo {m} is divisible by {g}, so it can never leave a remainder of 1."
            )
        })
        return {"answer": "\\text{No modular inverse exists}", "steps": steps}

    inv = int(sp.mod_inverse(a, m))
    reduced_a = a % m
    k_val = (a * inv - 1) // m

    steps.append({
        "step_number": 3,
        "title": "Apply Extended Euclidean Algorithm",
        "expression": f"{a} \\times ({x_coeff}) \\equiv 1 \\text{{ (mod }} {m}\\text{{)}} \\implies x \\equiv {inv} \\text{{ (mod }} {m}\\text{{)}}",
        "explanation": f"Reduce the Bézout coefficient {x_coeff} modulo {m} to obtain {inv}."
    })

    steps.append({
        "step_number": 4,
        "title": "Verification",
        "expression": f"{reduced_a if a != reduced_a else a} \\times {inv} = {a * inv} = {k_val} \\times {m} + 1 \\equiv 1 \\text{{ (mod }} {m}\\text{{)}} \\quad \\checkmark",
        "explanation": f"Verified ({a} * {inv}) mod {m} = 1."
    })

    return {"answer": str(inv), "steps": steps}


def _try_parse_modular_inverse(query: str):
    """Detect supported modular inverse input patterns and return (a_str, m_str) or None."""
    q = query.strip()

    # Pattern 1: mod_inverse(a, m), modinv(a, m), inverse_mod(a, m)
    func_name, args = _extract_func_call(q)
    if func_name in ('mod_inverse', 'modinv', 'inverse_mod'):
        if len(args) != 2:
            raise ApstinError(f"{func_name} requires exactly two integer arguments, e.g. {func_name}(3, 11).", category="Number Theory")
        return args[0], args[1]

    # Pattern 2: Mod(3^-1, 11) or Mod(3**-1, 11) or Mod(3^(-1), 11)
    if func_name == 'mod' and len(args) == 2:
        m_inv = re.match(r'^\(?\s*([+-]?\d+)\s*\)?\s*(?:\^|\*\*)\s*(?:\(\s*-1\s*\)|-1)$', args[0].strip())
        if m_inv:
            return m_inv.group(1), args[1]

    # Pattern 3: 3^-1 mod 11 or 3**-1 mod 11 or 3^(-1) mod 11
    m_infix_inv = re.match(r'^\(?\s*([+-]?\d+)\s*\)?\s*(?:\^|\*\*)\s*(?:\(\s*-1\s*\)|-1)\s+mod\s+(.+)$', q, re.IGNORECASE)
    if m_infix_inv:
        return m_infix_inv.group(1), m_infix_inv.group(2).strip()

    # Pattern 4: natural phrases like "modular inverse of 3 modulo 11" or "mod inverse(3, 11)"
    m_phrase = re.match(
        r'^(?:modular|mod)\s+inverse(?:\s+of)?\s+([+-]?\d+)\s+(?:modulo|mod|,)\s+([+-]?\d+)$',
        q,
        re.IGNORECASE
    )
    if m_phrase:
        return m_phrase.group(1), m_phrase.group(2)

    if re.match(r'^mod\s+inverse\s*\(', q, re.IGNORECASE):
        inner = re.sub(r'^mod\s+inverse\s*\(|\)$', '', q, flags=re.IGNORECASE).strip()
        p_args = _split_top_level_args(inner)
        if len(p_args) != 2:
            raise ApstinError("mod inverse requires two integer arguments, e.g. mod inverse(3, 11).", category="Number Theory")
        return p_args[0], p_args[1]

    return None


def solve_number_theory(query: str) -> dict:
    raw = (query or "").strip()
    if not raw:
        raise ApstinError("Empty Number Theory input provided.", category="Number Theory")

    # 1. Modular inverse patterns (must run before generic Mod)
    mod_inv_pair = _try_parse_modular_inverse(raw)
    if mod_inv_pair is not None:
        return _solve_modular_inverse(mod_inv_pair[0], mod_inv_pair[1])

    # 2. Infix modulo syntax: e.g. "17 mod 5"
    m_infix_mod = re.match(r'^(.+?)\s+mod\s+(.+)$', raw, re.IGNORECASE)
    if m_infix_mod:
        return _solve_mod([m_infix_mod.group(1).strip(), m_infix_mod.group(2).strip()])

    # 3. Function-call dispatch
    func_name, args = _extract_func_call(raw)
    if func_name:
        dispatch = {
            'gcd': _solve_gcd,
            'lcm': _solve_lcm,
            'factorint': _solve_factorint,
            'isprime': _solve_isprime,
            'prime': _solve_prime,
            'divisors': _solve_divisors,
            'totient': _solve_totient,
            'mod': _solve_mod,
        }
        if func_name in dispatch:
            return dispatch[func_name](args)

    raise ApstinError(
        "Unsupported Number Theory expression. Supported formats: gcd(a,b), lcm(a,b), "
        "factorint(n), isprime(n), prime(n), divisors(n), totient(n), Mod(a,b), and modular inverse.",
        category="Number Theory"
    )
