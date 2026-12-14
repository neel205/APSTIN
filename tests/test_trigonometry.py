import pytest
from services.parser_service import parse_and_solve
from solver.trigonometry import solve_trigonometry
from utils.errors import ApstinError


def _assert_modern_steps(res: dict, min_steps: int = 2):
    steps = res.get("steps")
    assert isinstance(steps, list) and len(steps) >= min_steps
    for idx, step in enumerate(steps, start=1):
        assert step.get("step_number") == idx
        assert isinstance(step.get("title"), str) and step["title"].strip()
        assert isinstance(step.get("expression"), str) and step["expression"].strip()
        assert isinstance(step.get("explanation"), str) and step["explanation"].strip()


def test_basic_standard_degree_angles_through_parse_and_solve():
    res_sin, cat1 = parse_and_solve("sin(30°)")
    assert cat1 == "Trigonometry"
    assert res_sin["answer"] == r"\frac{1}{2}"
    _assert_modern_steps(res_sin, min_steps=3)
    assert any("Degrees to Radians" in s["title"] for s in res_sin["steps"])

    res_cos, cat2 = parse_and_solve("cos(60°)")
    assert cat2 == "Trigonometry"
    assert res_cos["answer"] == r"\frac{1}{2}"
    _assert_modern_steps(res_cos, min_steps=3)

    res_tan, cat3 = parse_and_solve("tan(45°)")
    assert cat3 == "Trigonometry"
    assert res_tan["answer"] == "1"
    _assert_modern_steps(res_tan, min_steps=3)

    # Additional standard angles & reciprocal trig functions
    assert parse_and_solve("sin(0°)")[0]["answer"] == "0"
    assert parse_and_solve("sin(90°)")[0]["answer"] == "1"
    assert parse_and_solve("cos(45°)")[0]["answer"] == r"\frac{\sqrt{2}}{2}"
    assert parse_and_solve("sec(60°)")[0]["answer"] == "2"
    assert parse_and_solve("csc(30°)")[0]["answer"] == "2"
    assert parse_and_solve("cot(45°)")[0]["answer"] == "1"


def test_radian_basic_trig_and_identities():
    res_id, cat_id = parse_and_solve("sin(x)^2 + cos(x)^2")
    assert cat_id == "Trigonometry"
    assert res_id["answer"] == "1"
    _assert_modern_steps(res_id, min_steps=3)
    assert any("Pythagorean" in s["title"] for s in res_id["steps"])

    res_shorthand, cat_sh = parse_and_solve("sin²(x) + cos²(x)")
    assert cat_sh == "Trigonometry"
    assert res_shorthand["answer"] == "1"

    res_quot, cat_q = parse_and_solve("sin(x)/cos(x)")
    assert cat_q == "Trigonometry"
    assert res_quot["answer"] == r"\tan{\left(x \right)}"


def test_trigonometric_equations_general_solutions():
    res_sin, cat1 = parse_and_solve("sin(x) = 0")
    assert cat1 == "Trigonometry"
    assert res_sin["answer"] == r"x = n \pi \quad (n \in Z)"
    _assert_modern_steps(res_sin, min_steps=4)

    res_sin_wrap, cat1b = parse_and_solve("solve(sin(x) = 0)")
    assert cat1b == "Trigonometry"
    assert res_sin_wrap["answer"] == r"x = n \pi \quad (n \in Z)"

    res_sin_half, cat1c = parse_and_solve("sin(x) = 1/2")
    assert cat1c == "Trigonometry"
    assert res_sin_half["answer"] == r"x = \frac{\pi}{6} + 2 n \pi, \quad x = \frac{5 \pi}{6} + 2 n \pi \quad (n \in Z)"
    _assert_modern_steps(res_sin_half, min_steps=4)

    res_cos, cat2 = parse_and_solve("cos(x) = 1/2")
    assert cat2 == "Trigonometry"
    assert res_cos["answer"] == r"x = \frac{\pi}{3} + 2 n \pi, \quad x = \frac{5 \pi}{3} + 2 n \pi \quad (n \in Z)"
    _assert_modern_steps(res_cos, min_steps=4)

    res_tan, cat3 = parse_and_solve("tan(x) = 1")
    assert cat3 == "Trigonometry"
    assert res_tan["answer"] == r"x = \frac{\pi}{4} + n \pi \quad (n \in Z)"
    _assert_modern_steps(res_tan, min_steps=4)

    # No real solution case
    res_none, cat_none = parse_and_solve("sin(x) = 2")
    assert cat_none == "Trigonometry"
    assert "No real solution" in res_none["answer"]


def test_inverse_trigonometric_principal_values():
    res_asin, cat1 = parse_and_solve("asin(1/2)")
    assert cat1 == "Trigonometry"
    assert res_asin["answer"] == r"\frac{\pi}{6}"
    _assert_modern_steps(res_asin, min_steps=3)
    assert any("Principal Range" in s["title"] for s in res_asin["steps"])

    res_acos, cat2 = parse_and_solve("acos(1/2)")
    assert cat2 == "Trigonometry"
    assert res_acos["answer"] == r"\frac{\pi}{3}"
    _assert_modern_steps(res_acos, min_steps=3)

    res_atan, cat3 = parse_and_solve("atan(1)")
    assert cat3 == "Trigonometry"
    assert res_atan["answer"] == r"\frac{\pi}{4}"
    _assert_modern_steps(res_atan, min_steps=3)


def test_degree_and_radian_conversions():
    res_rad, cat_rad = parse_and_solve("rad(30)")
    assert cat_rad == "Trigonometry"
    assert res_rad["answer"] == r"\frac{\pi}{6}"
    _assert_modern_steps(res_rad, min_steps=4)

    res_rad45, _ = parse_and_solve("rad(45°)")
    assert res_rad45["answer"] == r"\frac{\pi}{4}"

    res_deg, cat_deg = parse_and_solve("deg(pi/6)")
    assert cat_deg == "Trigonometry"
    assert res_deg["answer"] == "30°"
    _assert_modern_steps(res_deg, min_steps=4)

    res_deg2, _ = parse_and_solve("deg(pi/2)")
    assert res_deg2["answer"] == "90°"


def test_hyperbolic_functions():
    res_sinh, cat1 = parse_and_solve("sinh(0)")
    assert cat1 == "Trigonometry"
    assert res_sinh["answer"] == "0"
    _assert_modern_steps(res_sinh, min_steps=3)
    assert any("Hyperbolic" in s["title"] for s in res_sinh["steps"])

    res_cosh, cat2 = parse_and_solve("cosh(0)")
    assert cat2 == "Trigonometry"
    assert res_cosh["answer"] == "1"

    res_tanh, cat3 = parse_and_solve("tanh(0)")
    assert cat3 == "Trigonometry"
    assert res_tanh["answer"] == "0"

    res_id, cat4 = parse_and_solve("cosh(x)^2 - sinh(x)^2")
    assert cat4 == "Trigonometry"
    assert res_id["answer"] == "1"

    res_ln, cat5 = parse_and_solve("tanh(ln(2))")
    assert cat5 == "Trigonometry"
    assert res_ln["answer"] == r"\frac{3}{5}"


@pytest.mark.parametrize("bad_query", [
    "tan(90°)",
    "tan(pi/2)",
    "sec(pi/2)",
    "csc(0)",
    "cot(0)",
    "asin(2)",
    "acos(-2)",
    "acosh(0)",
    "atanh(1)",
    "sin()",
    "deg()",
    "rad()",
    "sin(30",
    "sin(°)",
])
def test_undefined_and_invalid_inputs_raise_apstin_error(bad_query):
    with pytest.raises(ApstinError):
        parse_and_solve(bad_query)


def test_direct_empty_trigonometry_call():
    with pytest.raises(ApstinError):
        solve_trigonometry("   ")