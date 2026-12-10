from server_core import mcp
from db import _query, DEFAULT_LIMIT, paged

SALES_COLS = (
    "COUNT(DISTINCT o.OrderID) AS [No of Sales],"
    "ROUND(COALESCE(SUM(od.Quantity * p.Price), 0), 2) AS [Total Sales Amount] "
)

@mcp.tool()
def sales_summary_by_customer(customer:str | None = None, limit: int = 1000, offset: int = 0) -> dict:
    """Sales summary per customer (Customer Name, No of Sales, Total Sales
    Amount), highest total first. No of Sales is the number of orders. Total
    Sales Amount is quantity x the product's listed price. Optionally filter
    by part of the customer name. Returns up to `limit` rows (max 100); if
    has_more is true, call again with a larger offset. For sales details use
    list_customers_by_orders_details."""
    line_joins = ("FROM Customers c "
                 "LEFT JOIN Orders o ON o.CustomerID = c.CustomerID "
                 "LEFT JOIN OrderDetails od ON od.OrderID = o.OrderID "
                 "LEFT JOIN Products p ON p.ProductID = od.ProductID ")
    group = "GROUP BY c.CustomerID, c.CustomerName"
    where, params = "", ()

    if customer:
        where, params = "WHERE c.CustomerName LIKE ? COLLATE NOCASE ", (f"%{customer}%", )

    return paged(
        f"SELECT c.CustomerName AS [Customer Name], {SALES_COLS} "
        f"{line_joins} {where} {group} "
        "ORDER BY [Total Sales Amount] DESC, c.CustomerName",
        f"SELECT COUNT(*) AS n FROM (SELECT c.CustomerID {line_joins} {where} {group})",
        params,
        limit,
        offset,
        "customers"
    )


@mcp.tool()
def sales_summary_by_product(product:str | None = None, limit: int = 1000, offset: int = 0) -> dict:
    """Sales summary per product (Product Name, No of Sales, Total Sales
        Amount), highest total first. No of Sales is the number of orders. Total
        Sales Amount is quantity x the product's listed price. Optionally filter
        by part of the product name. Returns up to `limit` rows (max 100); if
        has_more is true, call again with a larger offset. For sales details use
        list_products_by_orders_details."""
    line_joins = (
        "FROM Products p "
        "LEFT JOIN OrderDetails od ON od.ProductID = p.ProductID "
        "LEFT JOIN Orders o ON o.OrderID = od.OrderID "
    )
    group = "GROUP BY p.productID, p.ProductName "
    where, params = "", ()

    if product:
        where, params = "WHERE p.ProductName LIKE ? COLLATE NOCASE ", (f"%{product}%",)

    return paged(
        f"SELECT p.ProductName AS [Product Name], {SALES_COLS} "
        f"{line_joins} {where} {group}"
         "ORDER BY [Total Sales Amount] DESC, p.ProductName",
         f"SELECT COUNT(*) AS n FROM (SELECT p.ProductID {line_joins} {where} {group})",
         params,
         limit,
         offset,
         "products"
    )

@mcp.tool()
def sales_summary_by_country(limit: int = DEFAULT_LIMIT, offset:int = 0) -> dict:
    """Sales summary per country (Country, No of Sales, Total Sales
            Amount), highest total first. No of Sales is the number of orders. Total
            Sales Amount is quantity x the product's listed price. Returns up to `limit` rows (max 100); if
            has_more is true, call again with a larger offset. For sales details use
            list_products_by_orders_details."""
    line_joins = (
        "FROM Customers c "
        "JOIN Orders o ON o.CustomerID = c.CustomerID "
        "JOIN OrderDetails od ON od.OrderID = o.OrderID "
        "JOIN Products p ON p.ProductID = od.ProductID"
    )
    group = "GROUP BY c.Country"
    params = ()

    return paged(
        f"SELECT c.Country, {SALES_COLS} "
        f"{line_joins} {group} "
        "ORDER BY [Total Sales Amount] DESC, c.Country",
        f"SELECT COUNT(*) AS n FROM (SELECT c.Country {line_joins} {group})",
        params,
        limit,
        offset,
        "countries"
    )