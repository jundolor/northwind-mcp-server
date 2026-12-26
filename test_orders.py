import sqlite3
from pathlib import Path

import pytest

from orders_tools import list_orders, get_order_details

DB = Path(__file__).parent / "northwind.db"

def raw(sql, params=()):
    """Independent read-only query, not going through the tools."""
    conn = sqlite3.connect(f"{DB.as_uri()}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()

def test_limit_is_capped_and_floored():
    big = list_orders(limit=100000)
    assert big["returned"] == min(100, big["total"])
    for bad in (0, -5):
        r = list_orders(limit=bad)
        assert r["returned"] == min(1, r["total"])

def test_offset_edge():
    assert list_orders(offset=-5)["offset"] == 0
    past = list_orders(offset=10_000_000)
    assert past["returned"] == 0 and past["has_more"] is False

def test_total_matches_database():
    assert list_orders()["total"] == raw("SELECT COUNT(*) FROM Orders")[0][0]

def test_pages_are_sorted_and_do_not_overlap_or_skip():
    seen, offset = [], 0
    while True:
        r = list_orders(limit=500, offset=offset)
        seen += [row["Order No"] for row in r["orders"]]
        if not r["has_more"]:
            break
        offset += r["returned"]
    assert seen == sorted(seen)
    assert len(seen) == len(set(seen)) == r["total"]

def test_order_details_match_database():
    oid, cust = raw(
        "SELECT o.OrderID, c.CustomerName FROM Orders o "
        "JOIN Customers c ON c.CustomerID = o.CustomerID "
        "ORDER BY o.OrderID LIMIT 1"
        )[0]
    first = list_orders(limit=1)
    assert first["Order No"] == oid
    assert first["Customer Name"] == cust

def test_order_details_match_database():
    oid = raw("SELECT OrderID FROM OrderDetails ORDER BY OrderID LIMIT 1")[0][0]
    n, qty = raw("SELECT COUNT(*), SUM(Quantity) FROM OrderDetails WHERE OrderID = ?", (oid,))[0]
    rows = get_order_details(oid)
    assert len(rows) == n 
    assert sum(r["Quantity"] for r in rows) == qty
    assert all(r["Order No"] == oid for r in rows)

@pytest.mark.parametrize("bad", [999999, 0, -1])
def test_order_details_unknown_returns_error_object(bad):
    r = get_order_details(bad)
    assert isinstance(r, list) and "error" in r[0]

def test_order_details_text_is_bound_not_pasted():
    # MCP validates int before this point; calling directly test the SQL layer
    r = get_order_details("1 OR 1=1")
    assert "error" in r[0]