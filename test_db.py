import sqlite3
from pathlib import Path

import pytest

from db import _query, paged, DEFAULT_LIMIT, MAX_LIMIT

DB = Path(__file__).parent / "northwind.db"

SELECT = "SELECT CustomerID FROM Customers ORDER BY CustomerID"
COUNT = "SELECT COUNT(*) AS n FROM Customers"

def total_customers():
    conn = sqlite3.connect(f"{DB.as_uri()}?mode=ro", uri=True)
    try:
        return conn.execute("SELECT COUNT(*) FROM Customers").fetchone()[0]
    finally:
        conn.close()

def test_limits_have_expected_values():
    assert DEFAULT_LIMIT == 20
    assert MAX_LIMIT == 100

def test_wrapper_shape_and_key_name():
    r = paged(SELECT, COUNT, (), 5, 0, "things")
    assert set(r) == {"total", "offset", "returned", "has_more", "things"}
    assert r["returned"] == len(r["things"]) == 5

def test_has_more_flips_on_last_page():
    total = total_customers()
    last = paged(SELECT, COUNT, (), 10, total - 3, "x")
    assert last["returned"] == 3 and last["has_more"] is False
    exact = paged(SELECT, COUNT, (), total, 0, "x") if total <= MAX_LIMIT else None
    if exact:
        assert exact["has_more"] is False

@pytest.mark.parametrize("limit,expected", [(0,1), (-5,1),(100000, MAX_LIMIT)])
def test_limit_is_clamped(limit, expected):
    r = paged(SELECT, COUNT, (), limit, 0, "x")
    assert r["returned"] == min(expected, r["total"])

def test_negative_offset_becomes_zero():
    assert paged(SELECT, COUNT, (), 5, -9, "x")["offset"] == 0

def test_params_are_bound_not_pasted():
    sel = "SELECT CustomerID FROM Customers WHERE CustomerName Like ?"
    cnt = "SELECT COUNT(*) AS n FROM Customers WHERE CustomerName LIKE ?"
    r = paged(sel, cnt, ("x' OR '1'='1",), 5, 0, "x")
    assert r["total"] == 0

def test_query_cannot_write():
    with pytest.raises(sqlite3.OperationalError):
        _query("UPDATE Customers SET City = 'X'")