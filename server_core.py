from mcp.server.mcpserver import MCPServer

INSTRUCTIONS = (
    "Read-only access to the Northwind sample database (fictional customers, "
    "suppliers, products and orders from 1996-1998). Use list_* tools to browse "
    "and get_* tools to fetch one record. Use sales_summary_* tools for totals "
    "(number of sales and total sales amount, by customer, product or country); "
    "do not page through list_* results to add things up. Total sales amount is "
    "quantity x the product's listed price. List and summary tools return 20 "
    "rows by default and at most 100 per call, with a total count. If has_more "
    "is true, call again with offset increased by the number of rows returned."
)

mcp = MCPServer("Northwind MCP Server", instructions=INSTRUCTIONS)