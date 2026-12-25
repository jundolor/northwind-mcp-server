import sqlite3
from pathlib import Path

import pytest

from db import _query
from customers_tools import (
    list_customers,
    list_customer_by_contacts,
    list_customers_by_orders_details,
    get_customer,
)

DB = Path(__file__).parent / "northwind.db"


def raw(sql, params=()):
    """Independent read-only query, not going through the tools."""
    conn = sqlite3.connect(f"{DB.as_uri()}?mode=ro", uri=True)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


# (id, callable taking limit/offset)
PAGED = [
    pytest.param(list_customers, id="list_customers"),
    pytest.param(lambda **kw: list_customer_by_contacts(contact="a", **kw),
                 id="list_customer_by_contacts"),
    pytest.param(list_customers_by_orders_details, id="list_customers_by_orders_details"),
]

# callables that take one filter string
FILTERED = [
    pytest.param(lambda s: list_customers(customer=s), id="list_customers"),
    pytest.param(lambda s: list_customer_by_contacts(contact=s), id="list_customer_by_contacts"),
    pytest.param(lambda s: list_customers_by_orders_details(customer=s),
                 id="list_customers_by_orders_details"),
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


def test_list_customers_total_matches_database():
    expected = raw("SELECT COUNT(*) FROM Customers")[0][0]
    assert list_customers()["total"] == expected


def test_orders_total_matches_database():
    expected = raw("SELECT COUNT(*) FROM Orders")[0][0]
    assert list_customers_by_orders_details()["total"] == expected


def test_orders_pages_do_not_overlap_or_skip():
    seen, offset = [], 0
    while True:
        r = list_customers_by_orders_details(limit=100, offset=offset)
        seen += [row["Order No"] for row in r["customers"]]
        if not r["has_more"]:
            break
        offset += r["returned"]
    assert len(seen) == len(set(seen)) == r["total"]


def test_get_customer_matches_database_and_ignores_case():
    name, country = raw("SELECT CustomerName, Country FROM Customers ORDER BY CustomerName LIMIT 1")[0]
    assert get_customer(name)["Country"] == country
    assert get_customer(name.upper())["Country"] == country


def test_get_customer_unknown_returns_error_object():
    r = get_customer("No Such Company")
    assert "error" in r


def test_database_is_read_only():
    with pytest.raises(Exception):
        _query("DELETE FROM Customers")