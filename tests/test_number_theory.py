import pytest
from services.parser_service import parse_and_solve
from solver.number_theory import solve_number_theory
from utils.errors import ApstinError


def _assert_modern_steps(res: dict, min_steps: int = 2):
    steps = res.get("steps")
    assert isinstance(steps, list) and len(steps) >= min_steps
    for idx, step in enumerate(steps, start=1):
        assert step.get("step_number") == idx
        assert isinstance(step.get("title"), str) and step["title"].strip()
        assert isinstance(step.get("expression"), str) and step["expression"].strip()
        assert isinstance(step.get("explanation"), str) and step["explanation"].strip()


def test_gcd_through_parse_and_solve():
    res, cat = parse_and_solve("gcd(48, 18)")
    assert cat == "Number Theory"
    assert res["answer"] == "6"
    _assert_modern_steps(res, min_steps=4)
    assert any("Euclidean" in s["title"] for s in res["steps"])

    # Negative and zero cases
    res_neg, cat_neg = parse_and_solve("gcd(-48, 18)")
    assert cat_neg == "Number Theory"
    assert res_neg["answer"] == "6"

    res_zero, cat_zero = parse_and_solve("gcd(0, 15)")
    assert cat_zero == "Number Theory"
    assert res_zero["answer"] == "15"


def test_lcm_through_parse_and_solve():
    res, cat = parse_and_solve("lcm(12, 18)")
    assert cat == "Number Theory"
    assert res["answer"] == "36"
    _assert_modern_steps(res, min_steps=4)
    assert any("Formula" in s["title"] for s in res["steps"])

    res_neg, cat_neg = parse_and_solve("lcm(-12, 18)")
    assert cat_neg == "Number Theory"
    assert res_neg["answer"] == "36"

    res_zero, cat_zero = parse_and_solve("lcm(0, 18)")
    assert cat_zero == "Number Theory"
    assert res_zero["answer"] == "0"


def test_factorint_through_parse_and_solve():
    res, cat = parse_and_solve("factorint(60)")
    assert cat == "Number Theory"
    assert res["answer"] == r"2^{2} \times 3 \times 5"
    _assert_modern_steps(res, min_steps=5)
    assert any("Divide by Prime Factor" in s["title"] for s in res["steps"])


def test_isprime_through_parse_and_solve():
    res_true, cat_true = parse_and_solve("isprime(97)")
    assert cat_true == "Number Theory"
    assert res_true["answer"] == r"\text{True}"
    _assert_modern_steps(res_true, min_steps=3)

    res_false, cat_false = parse_and_solve("isprime(91)")
    assert cat_false == "Number Theory"
    assert res_false["answer"] == r"\text{False}"
    _assert_modern_steps(res_false, min_steps=3)

    # Edge cases: 0, 1, negative
    for val in ("0", "1", "-7"):
        res_edge, cat_edge = parse_and_solve(f"isprime({val})")
        assert cat_edge == "Number Theory"
        assert res_edge["answer"] == r"\text{False}"


def test_prime_through_parse_and_solve():
    res, cat = parse_and_solve("prime(5)")
    assert cat == "Number Theory"
    assert res["answer"] == "11"
    _assert_modern_steps(res, min_steps=3)


def test_divisors_through_parse_and_solve():
    res, cat = parse_and_solve("divisors(12)")
    assert cat == "Number Theory"
    assert res["answer"] == "[1, 2, 3, 4, 6, 12]"
    _assert_modern_steps(res, min_steps=3)

    res_neg, cat_neg = parse_and_solve("divisors(-12)")
    assert cat_neg == "Number Theory"
    assert res_neg["answer"] == "[1, 2, 3, 4, 6, 12]"


def test_totient_through_parse_and_solve():
    res, cat = parse_and_solve("totient(9)")
    assert cat == "Number Theory"
    assert res["answer"] == "6"
    _assert_modern_steps(res, min_steps=4)

    res_one, cat_one = parse_and_solve("totient(1)")
    assert cat_one == "Number Theory"
    assert res_one["answer"] == "1"


def test_mod_through_parse_and_solve():
    res, cat = parse_and_solve("Mod(17, 5)")
    assert cat == "Number Theory"
    assert res["answer"] == "2"
    _assert_modern_steps(res, min_steps=3)

    res_infix, cat_infix = parse_and_solve("17 mod 5")
    assert cat_infix == "Number Theory"
    assert res_infix["answer"] == "2"

    res_neg, cat_neg = parse_and_solve("Mod(-17, 5)")
    assert cat_neg == "Number Theory"
    assert res_neg["answer"] == "3"


def test_modular_inverse_exists_and_nonexistent():
    # Routed through parse_and_solve using existing Mod / mod syntaxes
    for query in ("3^-1 mod 11", "Mod(3^-1, 11)", "modular inverse of 3 mod 11"):
        res, cat = parse_and_solve(query)
        assert cat == "Number Theory"
        assert res["answer"] == "4"
        _assert_modern_steps(res, min_steps=4)

    # Direct solver calls for function-style modular inverse names
    for direct_q in ("mod_inverse(3, 11)", "modinv(3, 11)", "mod inverse(3, 11)"):
        res_direct = solve_number_theory(direct_q)
        assert res_direct["answer"] == "4"
        _assert_modern_steps(res_direct, min_steps=4)

    # Non-existent inverse (gcd(6, 10) = 2 != 1)
    res_none, cat_none = parse_and_solve("6^-1 mod 10")
    assert cat_none == "Number Theory"
    assert "No modular inverse" in res_none["answer"]
    _assert_modern_steps(res_none, min_steps=3)
    assert any("not coprime" in s["explanation"] for s in res_none["steps"])


@pytest.mark.parametrize("bad_query", [
    "gcd(48)",
    "gcd(4.5, 18)",
    "gcd(x, 18)",
    "lcm(12)",
    "lcm(2.5, 4)",
    "factorint(0)",
    "factorint(1)",
    "factorint(-12)",
    "factorint(12.5)",
    "factorint()",
    "isprime(3.14)",
    "prime(0)",
    "prime(-5)",
    "prime(2.5)",
    "divisors(0)",
    "divisors(4.2)",
    "totient(0)",
    "totient(-9)",
    "totient(3.5)",
    "Mod(17, 0)",
    "Mod(17.5, 5)",
    "3^-1 mod 1",
    "3^-1 mod 0",
    "3^-1 mod -5",
])
def test_invalid_inputs_raise_apstin_error(bad_query):
    with pytest.raises(ApstinError):
        parse_and_solve(bad_query)
