import sqlite3
from pathlib import Path

import pytest

from products_tools import list_products, list_products_by_orders_details, get_product

DB = Path(__file__).parent / "northwind.db"

LINES_FROM = (
    "FROM OrderDetails od "
    "JOIN Products p ON p.ProductID = od.ProductID "
    "JOIN Orders o ON o.OrderID = od.OrderID "
    "JOIN Customers c ON c.CustomerID = o.CustomerID "
)


def raw(sql, params=()):
    """Independent read-only query, not going through the tools."""
    conn = sqlite3.connect(f"{DB.as_uri()}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def all_rows(tool):
    """Walk every page of a paged tool (both use the key 'products')."""
    rows, offset = [], 0
    while True:
        r = tool(limit=100, offset=offset)
        rows += r["products"]
        if not r["has_more"]:
            return rows
        offset += r["returned"]


PAGED = [
    pytest.param(list_products, id="list_products"),
    pytest.param(list_products_by_orders_details, id="list_products_by_orders_details"),
]
FILTERED = [
    pytest.param(lambda s: list_products(product=s), id="list_products"),
    pytest.param(lambda s: list_products_by_orders_details(product=s),
                 id="list_products_by_orders_details"),
]


@pytest.mark.parametrize("tool", PAGED)
def test_limit_is_capped_and_floored(tool):
    big = tool(limit=100000)
    assert big["returned"] == min(100, big["total"])
    for bad in (0, -5):
        r = tool(limit=bad)
        assert r["returned"] == min(1, r["total"])


@pytest.mark.parametrize("tool", PAGED)
def test_offset_edges(tool):
    assert tool(offset=-5)["offset"] == 0
    past = tool(offset=10_000_000)
    assert past["returned"] == 0 and past["has_more"] is False


@pytest.mark.parametrize("tool", FILTERED)
def test_no_match_is_not_an_error(tool):
    r = tool("zzzz-no-such-thing")
    assert r["total"] == 0 and r["returned"] == 0 and "error" not in r


@pytest.mark.parametrize("tool", FILTERED)
def test_injection_string_matches_nothing(tool):
    assert tool("x' OR '1'='1")["total"] == 0


def test_list_products_total_and_filter_match_database():
    assert list_products()["total"] == raw("SELECT COUNT(*) FROM Products")[0][0]
    expected = raw("SELECT COUNT(*) FROM Products WHERE ProductName LIKE ?", ("%a%",))[0][0]
    assert list_products(product="a")["total"] == expected


def test_list_products_all_pages_match_database():
    got = [(r["Product Name"], r["Unit"], r["Price"]) for r in all_rows(list_products)]
    expected = raw("SELECT ProductName, Unit, Price FROM Products ORDER BY ProductName, ProductID")
    assert got == expected


def test_order_lines_total_matches_database():
    expected = raw("SELECT COUNT(*) " + LINES_FROM)[0][0]
    assert list_products_by_orders_details()["total"] == expected


def test_order_lines_all_pages_match_database_in_order():
    got = [(r["Product Name"], r["Order No"], r["Quantity"])
           for r in all_rows(list_products_by_orders_details)]
    expected = raw("SELECT p.ProductName, od.OrderID, od.Quantity " + LINES_FROM +
                   "ORDER BY p.ProductName, od.OrderDetailID")
    assert got == expected


def test_order_lines_filter_matches_database():
    name = raw("SELECT p.ProductName " + LINES_FROM + "ORDER BY p.ProductName LIMIT 1")[0][0]
    expected = raw("SELECT COUNT(*) " + LINES_FROM + "WHERE p.ProductName LIKE ?",
                   (f"%{name}%",))[0][0]
    assert list_products_by_orders_details(product=name)["total"] == expected


def test_get_product_matches_database_and_ignores_case():
    name, price, supplier, category = raw(
        "SELECT p.ProductName, p.Price, s.SupplierName, c.CategoryName "
        "FROM Products p "
        "JOIN Suppliers s ON s.SupplierID = p.SupplierID "
        "JOIN Categories c ON c.CategoryID = p.CategoryID "
        "ORDER BY p.ProductName LIMIT 1")[0]
    for variant in (name, name.upper()):
        r = get_product(variant)
        assert r["Price"] == price
        assert r["Supplier Name"] == supplier
        assert r["Category Name"] == category


@pytest.mark.parametrize("bad", ["No Such Product", "x' OR '1'='1"])
def test_get_product_unknown_returns_error_object(bad):
    r = get_product(bad)
    assert isinstance(r, dict) and "error" in r