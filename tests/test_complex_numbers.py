import pytest
from services.parser_service import parse_and_solve
from solver.complex_numbers import solve_complex
from utils.errors import ApstinError


def _assert_modern_steps(res: dict, min_steps: int = 2):
    steps = res.get("steps")
    assert isinstance(steps, list) and len(steps) >= min_steps
    for idx, step in enumerate(steps, start=1):
        assert step.get("step_number") == idx
        assert isinstance(step.get("title"), str) and step["title"].strip()
        assert isinstance(step.get("expression"), str) and step["expression"].strip()
        assert isinstance(step.get("explanation"), str) and step["explanation"].strip()


def test_basic_complex_arithmetic_through_parse_and_solve():
    # 1. Addition: (2+3i)+(4-5i) = 6-2i
    res_add, cat1 = parse_and_solve("(2+3i)+(4-5i)")
    assert cat1 == "Complex Numbers"
    assert res_add["answer"] == "6 - 2 i"
    _assert_modern_steps(res_add, min_steps=3)

    # 2. Subtraction: (5+2i)-(3+i) = 2+i
    res_sub, cat2 = parse_and_solve("(5+2i)-(3+i)")
    assert cat2 == "Complex Numbers"
    assert res_sub["answer"] == "2 + i"
    _assert_modern_steps(res_sub, min_steps=3)

    # 3. Multiplication: (2+3i)(1+2i) = -4+7i
    res_mul, cat3 = parse_and_solve("(2+3i)(1+2i)")
    assert cat3 == "Complex Numbers"
    assert res_mul["answer"] == "-4 + 7 i"
    _assert_modern_steps(res_mul, min_steps=3)

    # 4. Division: (3+4i)/(1-i) = -1/2+7i/2
    res_div, cat4 = parse_and_solve("(3+4i)/(1-i)")
    assert cat4 == "Complex Numbers"
    assert res_div["answer"] == r"- \frac{1}{2} + \frac{7 i}{2}"
    _assert_modern_steps(res_div, min_steps=4)
    assert any("Conjugate" in s["title"] for s in res_div["steps"])


def test_conjugate_modulus_and_real_imag_parts():
    # 5. Conjugate
    res_conj, cat1 = parse_and_solve("conjugate(3+4i)")
    assert cat1 == "Complex Numbers"
    assert res_conj["answer"] == "3 - 4 i"
    _assert_modern_steps(res_conj, min_steps=3)
    assert any("Conjugate Formula" in s["title"] for s in res_conj["steps"])

    # 6. Modulus
    res_abs, cat2 = parse_and_solve("abs(3+4i)")
    assert cat2 == "Complex Numbers"
    assert res_abs["answer"] == "5"
    _assert_modern_steps(res_abs, min_steps=4)
    assert any("Modulus Formula" in s["title"] for s in res_abs["steps"])

    # 7. Real and imaginary part extraction
    res_re, cat3 = parse_and_solve("re(3+4i)")
    assert cat3 == "Complex Numbers"
    assert res_re["answer"] == "3"
    _assert_modern_steps(res_re, min_steps=2)

    res_im, cat4 = parse_and_solve("im(3+4i)")
    assert cat4 == "Complex Numbers"
    assert res_im["answer"] == "4"
    _assert_modern_steps(res_im, min_steps=2)


def test_argument_all_four_quadrants_and_zero_rejection():
    # 8. Argument across all 4 quadrants + axes
    q1, cat1 = parse_and_solve("arg(1+i)")
    assert cat1 == "Complex Numbers"
    assert q1["answer"] == r"\frac{\pi}{4}"
    _assert_modern_steps(q1, min_steps=3)
    assert "Quadrant I" in q1["steps"][1]["expression"]

    q2, cat2 = parse_and_solve("arg(-1+i)")
    assert cat2 == "Complex Numbers"
    assert q2["answer"] == r"\frac{3 \pi}{4}"
    assert "Quadrant II" in q2["steps"][1]["expression"]

    q3, cat3 = parse_and_solve("arg(-1-i)")
    assert cat3 == "Complex Numbers"
    assert q3["answer"] == r"- \frac{3 \pi}{4}"
    assert "Quadrant III" in q3["steps"][1]["expression"]

    q4, cat4 = parse_and_solve("arg(1-i)")
    assert cat4 == "Complex Numbers"
    assert q4["answer"] == r"- \frac{\pi}{4}"
    assert "Quadrant IV" in q4["steps"][1]["expression"]

    neg_real, _ = parse_and_solve("arg(-5)")
    assert neg_real["answer"] == r"\pi"

    pos_imag, _ = parse_and_solve("arg(2i)")
    assert pos_imag["answer"] == r"\frac{\pi}{2}"

    # 9. Argument of zero is rejected
    with pytest.raises(ApstinError):
        parse_and_solve("arg(0)")


def test_polar_form_conversion():
    # 10. Polar form preserving exact values, showing modulus and argument separately
    res, cat = parse_and_solve("polar(1+i)")
    assert cat == "Complex Numbers"
    assert r"\sqrt{2}" in res["answer"]
    assert r"\frac{\pi}{4}" in res["answer"]
    _assert_modern_steps(res, min_steps=4)
    titles = [s["title"] for s in res["steps"]]
    assert any("Modulus" in t for t in titles)
    assert any("Argument" in t for t in titles)


def test_integer_powers_and_de_moivre_theorem():
    # 11. Integer powers
    res_p4, cat1 = parse_and_solve("(1+i)^4")
    assert cat1 == "Complex Numbers"
    assert res_p4["answer"] == "-4"
    _assert_modern_steps(res_p4, min_steps=3)

    res_i3, cat2 = parse_and_solve("i^3")
    assert cat2 == "Complex Numbers"
    assert res_i3["answer"] == "- i"

    res_neg, cat3 = parse_and_solve("(1+i)^(-2)")
    assert cat3 == "Complex Numbers"
    assert res_neg["answer"] == r"- \frac{i}{2}"

    # 13. De Moivre's theorem
    res_dm, cat4 = parse_and_solve("(1+i)^5")
    assert cat4 == "Complex Numbers"
    assert res_dm["answer"] == "-4 - 4 i"
    assert any("De Moivre" in s["title"] for s in res_dm["steps"])

    # Direct De Moivre trig-polar power verification
    res_trig_dm = solve_complex("(cos(pi/6) + i*sin(pi/6))^3")
    assert res_trig_dm["answer"] == "i"
    assert any("De Moivre" in s["title"] for s in res_trig_dm["steps"])


def test_square_roots_and_nth_roots_with_all_distinct_roots():
    # 12. Square roots and nth roots (all distinct roots + periodicity)
    res_sq, cat1 = parse_and_solve("sqrt(3+4i)")
    assert cat1 == "Complex Numbers"
    assert "2 + i" in res_sq["answer"]
    assert "-2 - i" in res_sq["answer"]
    _assert_modern_steps(res_sq, min_steps=4)
    assert any("Periodicity" in s["title"] for s in res_sq["steps"])

    res_pow, cat2 = parse_and_solve("(3+4i)^(1/2)")
    assert cat2 == "Complex Numbers"
    assert "2 + i" in res_pow["answer"]
    assert "-2 - i" in res_pow["answer"]

    res_cube, cat3 = parse_and_solve("roots(8i, 3)")
    assert cat3 == "Complex Numbers"
    assert r"\sqrt{3} + i" in res_cube["answer"]
    assert r"- \sqrt{3} + i" in res_cube["answer"]
    assert "- 2 i" in res_cube["answer"] or "-2 i" in res_cube["answer"]
    assert "All 3 Distinct Roots" in res_cube["steps"][2]["title"]


def test_eulers_formula_and_identity():
    # 14. exp(i*pi) = -1
    res_id, cat1 = parse_and_solve("exp(i*pi)")
    assert cat1 == "Complex Numbers"
    assert res_id["answer"] == "-1"
    _assert_modern_steps(res_id, min_steps=3)

    res_pow_id, cat1b = parse_and_solve("e^(i*pi)")
    assert cat1b == "Complex Numbers"
    assert res_pow_id["answer"] == "-1"

    # 15. Euler's formula symbolic & exact angle
    res_sym, cat2 = parse_and_solve("exp(i*x)")
    assert cat2 == "Complex Numbers"
    assert r"\cos{\left(x \right)}" in res_sym["answer"]
    assert r"\sin{\left(x \right)}" in res_sym["answer"]
    assert any("Euler" in s["title"] for s in res_sym["steps"])

    res_pi3, cat3 = parse_and_solve("exp(i*pi/3)")
    assert cat3 == "Complex Numbers"
    assert r"\frac{1}{2}" in res_pi3["answer"]
    assert r"\frac{\sqrt{3} i}{2}" in res_pi3["answer"]

    res_theta, cat4 = parse_and_solve("e^(i*θ)")
    assert cat4 == "Complex Numbers"
    assert r"\cos" in res_theta["answer"] and r"\sin" in res_theta["answer"]

    # Direct call also handles adjacency e^(iθ)
    res_theta_adj = solve_complex("e^(iθ)")
    assert r"\cos" in res_theta_adj["answer"] and r"\sin" in res_theta_adj["answer"]


def test_identifiers_and_implicit_multiplication_preserved():
    # 16. sin(x), pi, and exp(x) remain intact (not corrupted into sIn/pI/exp)
    res_mix1 = solve_complex("sin(pi/6) + 2i")
    assert res_mix1["answer"] == r"\frac{1}{2} + 2 i"

    res_mix2, cat2 = parse_and_solve("exp(2) + 3i")
    assert cat2 == "Complex Numbers"
    assert res_mix2["answer"] == r"e^{2} + 3 i"

    res_mix3 = solve_complex("sin(x) + 3i")
    assert res_mix3["answer"] == r"\sin{\left(x \right)} + 3 i"

    # Standalone non-complex queries still parse and route properly
    res_sin, c_sin = parse_and_solve("sin(x)")
    assert c_sin == "Trigonometry"
    assert r"\sin{\left(x \right)}" in res_sin["answer"]

    res_exp, c_exp = parse_and_solve("exp(x)")
    assert c_exp == "Algebra"
    assert solve_complex("exp(x)")["answer"] == "e^{x}"
    assert solve_complex("xi")["answer"] == r"\xi"

    res_pi, c_pi = parse_and_solve("pi")
    assert c_pi == "Arithmetic"
    assert res_pi["answer"] == r"\pi"

    # 17. 3i, -2i, and implicit multiplication
    res_3i, c3i = parse_and_solve("3i")
    assert c3i == "Complex Numbers"
    assert res_3i["answer"] == "3 i"

    res_neg2i, cn2i = parse_and_solve("-2i")
    assert cn2i == "Complex Numbers"
    assert res_neg2i["answer"] == "- 2 i"

    res_imp1, c_imp1 = parse_and_solve("2(3+4i)")
    assert c_imp1 == "Complex Numbers"
    assert res_imp1["answer"] == "6 + 8 i"

    res_imp2, c_imp2 = parse_and_solve("i(2+3i)")
    assert c_imp2 == "Complex Numbers"
    assert res_imp2["answer"] == "-3 + 2 i"

    res_imp3, c_imp3 = parse_and_solve("3i(1-i)")
    assert c_imp3 == "Complex Numbers"
    assert res_imp3["answer"] == "3 + 3 i"


@pytest.mark.parametrize("bad_query", [
    "(3+4i)/0",
    "(1+i)/(i-i)",
    "(0*i)^(-2)",
    "polar(0+0i)",
    "arg(0)",
    "roots(1+i, 1)",
    "roots(1+i, 0)",
    "roots(1+i, -2)",
    "roots(1+i, 2.5)",
    "roots(1+i)",
    "conjugate()",
    "abs()",
    "(2+3i",
    "2+3i)",
    "3i+",
])
def test_division_by_zero_and_malformed_inputs(bad_query):
    # 18. Division by zero and malformed input
    with pytest.raises(ApstinError):
        parse_and_solve(bad_query)


def test_direct_zero_power_polar_and_empty_complex_input():
    with pytest.raises(ApstinError):
        solve_complex("0^(-2)")
    with pytest.raises(ApstinError):
        solve_complex("polar(0)")
    with pytest.raises(ApstinError):
        solve_complex("   ")
