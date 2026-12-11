import pytest
from services.parser_service import parse_and_solve
from utils.errors import ApstinError

def test_two_matrices_addition():
    res, cat = parse_and_solve("Matrix([[1, 2], [3, 4]]) + Matrix([[5, 6], [7, 8]])")
    assert cat == "Matrices"
    assert "\\begin{bmatrix}" in res["answer"]
    assert "6" in res["answer"] and "8" in res["answer"] and "10" in res["answer"] and "12" in res["answer"]

def test_three_matrices_addition():
    res, cat = parse_and_solve("[[1, 2], [3, 4]] + [[5, 6], [7, 8]] + [[9, 10], [11, 12]]")
    assert cat == "Matrices"
    assert len(res["steps"]) == 2
    assert "15" in res["answer"] and "18" in res["answer"] and "21" in res["answer"] and "24" in res["answer"]

def test_four_matrices_addition():
    res, cat = parse_and_solve("[[1, 2], [3, 4]] + [[5, 6], [7, 8]] + [[9, 10], [11, 12]] + [[13, 14], [15, 16]]")
    assert cat == "Matrices"
    assert len(res["steps"]) == 3
    assert "28" in res["answer"] and "32" in res["answer"] and "36" in res["answer"] and "40" in res["answer"]

def test_five_matrices_addition():
    res, cat = parse_and_solve("[[1,0],[0,1]] + [[2,0],[0,2]] + [[3,0],[0,3]] + [[4,0],[0,4]] + [[5,0],[0,5]]")
    assert cat == "Matrices"
    assert len(res["steps"]) == 4
    assert "15" in res["answer"]

def test_mixed_operations_precedence():
    # A * B + C * D
    res, cat = parse_and_solve("[[1, 2], [3, 4]] * [[2, 0], [1, 2]] + [[3, 1], [0, 2]] * [[1, 1], [2, 2]]")
    assert cat == "Matrices"
    assert len(res["steps"]) == 3
    assert "Multiplication" in res["steps"][0]["title"]
    assert "Multiplication" in res["steps"][1]["title"]
    assert "Addition" in res["steps"][2]["title"]

def test_scalar_multiplication():
    res, cat = parse_and_solve("2 * [[1, 2], [3, 4]] + 3 * [[5, 6], [7, 8]]")
    assert cat == "Matrices"
    assert len(res["steps"]) == 3
    assert "17" in res["answer"] and "22" in res["answer"] and "27" in res["answer"] and "32" in res["answer"]

def test_incompatible_dimensions_error():
    with pytest.raises(ApstinError) as exc_info:
        parse_and_solve("[[1, 2], [3, 4]] + [[1, 2]]")
    assert "Dimensions must match" in str(exc_info.value)
