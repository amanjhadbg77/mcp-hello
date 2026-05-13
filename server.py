"""
Hello-world MCP server (stdio).

Run:
  pip install -e .
  python server.py

Or with uv:
  uv sync && uv run python server.py

Test with MCP Inspector (HTTP mode only) or add to Cursor as a stdio server
pointing at your Python interpreter and this file.
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Hello World")


@mcp.tool()
def say_hello(name: str = "World") -> str:
    """Return a short greeting. Use this when the user wants a hello from the server."""
    return f"Holla, {name}!"


@mcp.resource("hello://static")
def hello_resource() -> str:
    """A tiny read-only snippet of text for the model context."""
    return "Hello from the hello://static resource."


@mcp.prompt()
def hello_prompt(name: str = "friend") -> str:
    """Suggest wording for a one-line friendly greeting."""
    return f"Write a single friendly sentence that greets someone named {name}."


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
