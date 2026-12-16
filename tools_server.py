from app import Call, analyze
from mcp.server.fastmcp import FastMCP

server = FastMCP("SalesMind")


@server.tool()
def prepare_call(request: Call) -> dict:
    """Analyze a mock call without saving or sending a follow-up."""
    return analyze(request)


if __name__ == "__main__":
    server.run(transport="stdio")
