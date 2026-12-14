import pytest
from services.parser_service import detect_category, parse_and_solve
from utils.errors import ApstinError


@pytest.mark.parametrize("query, expected_category", [
    # Existing 5 core solver categories
    ("25 + 15 * 2", "Arithmetic"),
    ("factor(x^2 - 9)", "Algebra"),
    ("integrate(x^2, x)", "Calculus"),
    ("det(Matrix([[1,2],[3,4]]))", "Matrices"),
    ("mean([2,4,6])", "Statistics"),
    # Eleven audited categories (routing tested independently of solver completeness)
    ("area(circle, 5)", "Geometry"),
    ("distance((0,0),(3,4))", "Coordinate Geometry"),
    ("simple_interest(1000,5,2)", "Financial Mathematics"),
    ("union({1,2},{2,3})", "Set Theory"),
    ("convert(5,km,m)", "Unit Conversions"),
    ("dot([1,2,3],[4,5,6])", "Vector Mathematics"),
    ("A AND B OR NOT A", "Boolean Algebra"),
    ("(2+3i)+(4-5i)", "Complex Numbers"),
    ("Sum(k,(k,1,10))", "Sequences & Series"),
    ("sin(pi/6)", "Trigonometry"),
    ("factorint(60)", "Number Theory"),
])
def test_category_routing_all_16_categories(query, expected_category):
    assert detect_category(query) == expected_category


@pytest.mark.parametrize("query, expected_category", [
    # Explicit collision regression cases
    ("distance((0,0),(3,4))", "Coordinate Geometry"),
    ("tan(x)", "Trigonometry"),
    ("vector([1,2])", "Vector Mathematics"),
    ("A or B", "Boolean Algebra"),
    ("factorint(60)", "Number Theory"),
    ("factor(x^2 - 9)", "Algebra"),
    ("intersect({1,2},{2,3})", "Set Theory"),
    ("sec(x)", "Trigonometry"),
    ("sin(pi/6)", "Trigonometry"),
    ("3i", "Complex Numbers"),
    ("solve(sin(x)=0)", "Trigonometry"),
    ("solve(x^2+5x+6=0)", "Algebra"),
    # Calculus wrapping trig must remain Calculus
    ("integrate(sin(x))", "Calculus"),
    ("diff(sin(x)*cos(x))", "Calculus"),
    ("limit(sin(x)/x, x, 0)", "Calculus"),
    # Additional math keyboard / keyword checks
    ("Product(k,(k,1,4))", "Sequences & Series"),
    ("prime(5)", "Number Theory"),
    ("isprime(17)", "Number Theory"),
    ("asin(0.5)", "Trigonometry"),
    ("sinh(x)", "Trigonometry"),
    ("cross([1,0,0],[0,1,0])", "Vector Mathematics"),
    ("area of circle r=5", "Geometry"),
    # Number Theory modular inverse & Matrix inverse separation
    ("mod_inverse(3, 11)", "Number Theory"),
    ("modinv(3, 11)", "Number Theory"),
    ("inverse_mod(3, 11)", "Number Theory"),
    ("mod inverse(3, 11)", "Number Theory"),
    ("inv(Matrix([[1,2],[3,4]]))", "Matrices"),
    ("inverse(Matrix([[1,2],[3,4]]))", "Matrices"),
    ("Matrix([[1,2],[3,4]])^-1", "Matrices"),
    ("[[1,2],[3,4]] * inverse([[1,0],[0,1]])", "Matrices"),
    # Unicode superscripts on trigonometric functions
    ("sin²(x) + cos²(x)", "Trigonometry"),
    ("sin³(x)", "Trigonometry"),
    ("cos²(x) + tan²(x)", "Trigonometry"),
    ("solve(sin²(x) = 1)", "Trigonometry"),
    # Complex + Trigonometry combinations vs ordinary Trigonometry / other words containing 'i'
    ("sin(pi/6) + 2i", "Complex Numbers"),
    ("sin(x) + 3i", "Complex Numbers"),
    ("(cos(pi/6) + i*sin(pi/6))^3", "Complex Numbers"),
    ("exp(i*pi)", "Complex Numbers"),
    ("cos(pi/6)", "Trigonometry"),
    ("tan(45°)", "Trigonometry"),
    ("pi", "Arithmetic"),
    ("exp(x)", "Algebra"),
])
def test_routing_collision_regressions(query, expected_category):
    assert detect_category(query) == expected_category


def test_complex_trig_combination_routes_and_solves_end_to_end():
    res1, cat1 = parse_and_solve("sin(pi/6) + 2i")
    assert cat1 == "Complex Numbers"
    assert res1["answer"] == r"\frac{1}{2} + 2 i"

    res2, cat2 = parse_and_solve("sin(x) + 3i")
    assert cat2 == "Complex Numbers"
    assert res2["answer"] == r"\sin{\left(x \right)} + 3 i"

    res3, cat3 = parse_and_solve("(cos(pi/6) + i*sin(pi/6))^3")
    assert cat3 == "Complex Numbers"
    assert res3["answer"] == "i"

    res4, cat4 = parse_and_solve("exp(i*pi)")
    assert cat4 == "Complex Numbers"
    assert res4["answer"] == "-1"

    # Preserved ordinary Trigonometry routing
    res_cos, c_cos = parse_and_solve("cos(pi/6)")
    assert c_cos == "Trigonometry"
    assert res_cos["answer"] == r"\frac{\sqrt{3}}{2}"

    res_tan, c_tan = parse_and_solve("tan(45°)")
    assert c_tan == "Trigonometry"
    assert res_tan["answer"] == "1"


def test_trigonometry_superscript_routes_and_solves_end_to_end():
    res1, cat1 = parse_and_solve("sin²(x) + cos²(x)")
    assert cat1 == "Trigonometry"
    assert res1["answer"] == "1"

    res2, cat2 = parse_and_solve("sin³(x)")
    assert cat2 == "Trigonometry"
    assert r"\sin^{3}" in res2["answer"]

    res3, cat3 = parse_and_solve("cos²(x) + tan²(x)")
    assert cat3 == "Trigonometry"
    assert isinstance(res3.get("answer"), str) and res3["answer"].strip()

    res4, cat4 = parse_and_solve("solve(sin²(x) = 1)")
    assert cat4 == "Trigonometry"
    assert r"\pi" in res4["answer"] and "n" in res4["answer"]


def test_modular_inverse_routes_and_solves_end_to_end():
    for query in ("mod_inverse(3, 11)", "modinv(3, 11)", "inverse_mod(3, 11)", "mod inverse(3, 11)"):
        res, cat = parse_and_solve(query)
        assert cat == "Number Theory"
        assert res["answer"] == "4"

    res_mat, cat_mat = parse_and_solve("inv(Matrix([[1,2],[3,4]]))")
    assert cat_mat == "Matrices"
    assert r"\begin{bmatrix}" in res_mat["answer"]


def test_core_solvers_still_execute_accurately():
    res, cat = parse_and_solve("25 + 15 * 2")
    assert cat == "Arithmetic"
    assert res["answer"] == "55"

    res, cat = parse_and_solve("factor(x^2 - 9)")
    assert cat == "Algebra"
    assert "x - 3" in res["answer"] and "x + 3" in res["answer"]

    res, cat = parse_and_solve("integrate(x^2, x)")
    assert cat == "Calculus"
    assert "x^{3}" in res["answer"]

    res, cat = parse_and_solve("det(Matrix([[1,2],[3,4]]))")
    assert cat == "Matrices"
    assert res["answer"] == "-2"

    res, cat = parse_and_solve("mean([2,4,6])")
    assert cat == "Statistics"
    assert res["answer"] == "4.0"


def test_implicit_multiplication_preserved():
    res1, cat1 = parse_and_solve("3x")
    assert cat1 == "Algebra"
    assert "0" in res1["answer"]

    res2, cat2 = parse_and_solve("2m + 3")
    assert cat2 == "Arithmetic"
    assert "2 m + 3" in res2["answer"]

    res3, cat3 = parse_and_solve("2(x+1)")
    assert cat3 == "Algebra"
    assert "-1" in res3["answer"]


def test_empty_query_raises_apstin_error():
    with pytest.raises(ApstinError):
        detect_category("   ")
    with pytest.raises(ApstinError):
        parse_and_solve("")
