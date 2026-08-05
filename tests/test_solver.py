import pytest
from services.parser_service import parse_and_solve

def test_arithmetic():
    res, cat = parse_and_solve("2+5*3")
    assert cat == "Arithmetic"
    assert res["answer"] == "17"

def test_algebra():
    res, cat = parse_and_solve("factor(x**2 - 9)")
    assert cat == "Algebra"
    assert "x - 3" in res["answer"] or "x" in res["answer"]
    
def test_calculus():
    res, cat = parse_and_solve("diff(x**3)")
    assert cat == "Calculus"
    assert "3" in res["answer"] and "x" in res["answer"]

def test_matrices():
    res, cat = parse_and_solve("Matrix([[1,2],[3,4]])")
    assert cat == "Matrices"
    assert "\\begin{bmatrix}" in res["answer"]

def test_matrix_operations():
    # Addition
    res, cat = parse_and_solve("Matrix([[1,2],[3,4]]) + Matrix([[1,2],[3,4]])")
    assert cat == "Matrices"
    assert "\\begin{bmatrix}" in res["answer"]
    assert "2" in res["answer"] and "4" in res["answer"] and "6" in res["answer"] and "8" in res["answer"]
    assert "\\begin{aligned}" in res["steps"][2]["expression"]

    # Subtraction
    res_sub, cat_sub = parse_and_solve("Matrix([[5,6],[7,8]]) - Matrix([[1,2],[3,4]])")
    assert cat_sub == "Matrices"
    assert "4" in res_sub["answer"]

    # Multiplication
    res_mul, cat_mul = parse_and_solve("Matrix([[1,2],[3,4]]) * Matrix([[2,0],[1,2]])")
    assert cat_mul == "Matrices"
    assert "\\begin{bmatrix}" in res_mul["answer"]

    # Determinant
    res_det, cat_det = parse_and_solve("det(Matrix([[1,2],[3,4]]))")
    assert cat_det == "Matrices"
    assert res_det["answer"] == "-2"

def test_supported_function_syntaxes():
    # solve(x^2+5x+6=0)
    res, cat = parse_and_solve("solve(x^2+5x+6=0)")
    assert cat == "Algebra"
    assert "x" in res["answer"]

    # x^2+5x+6=0
    res, cat = parse_and_solve("x^2+5x+6=0")
    assert cat == "Algebra"
    assert "x" in res["answer"]

    # 2*x+5=11
    res, cat = parse_and_solve("2*x+5=11")
    assert cat == "Algebra"
    assert "3" in res["answer"]

    # factor(x^2-9)
    res, cat = parse_and_solve("factor(x^2-9)")
    assert cat == "Algebra"
    assert "x - 3" in res["answer"] or "x + 3" in res["answer"]

    # expand((x+2)^2)
    res, cat = parse_and_solve("expand((x+2)^2)")
    assert cat == "Algebra"
    assert "4" in res["answer"]

    # simplify((x^2-1)/(x-1))
    res, cat = parse_and_solve("simplify((x^2-1)/(x-1))")
    assert cat == "Algebra"
    assert "x + 1" in res["answer"]

    # differentiate(x^3+2*x)
    res, cat = parse_and_solve("differentiate(x^3+2*x)")
    assert cat == "Calculus"
    assert "3" in res["answer"]

    # integrate(x^2)
    res, cat = parse_and_solve("integrate(x^2)")
    assert cat == "Calculus"
    assert "3" in res["answer"] or "x" in res["answer"]

