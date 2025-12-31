from __future__ import annotations

import argparse
import json
import os
import sqlite3
from typing import Any

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from sql_guard import ensure_read_only, normalize_sqlite_uri

# Load environment variables
load_dotenv()

# Default host and port can be overridden by command-line args or environment variables
DEFAULT_HOST = os.getenv("MCP_SERVER_HOST", "localhost")
DEFAULT_PORT = int(os.getenv("MCP_SERVER_PORT", "9000"))

# Will be initialized in main() with proper settings
mcp = None


def _connect_ro(db_path: str) -> sqlite3.Connection:
    uri = normalize_sqlite_uri(db_path)
    con = sqlite3.connect(uri, uri=True, check_same_thread=False)
    con.row_factory = sqlite3.Row
    # Extra safety: tell SQLite to reject writes even if they slip through.
    con.execute("PRAGMA query_only = ON;")
    return con


def main() -> None:
    global mcp
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--stdio", action="store_true", help="Run as MCP stdio server (for MCP Client).")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Host to bind HTTP server (default: {DEFAULT_HOST}).")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Port to bind HTTP server (default: {DEFAULT_PORT}).")
    parser.add_argument("--transport", choices=["sse", "streamable-http"], default="streamable-http", 
                       help="HTTP transport type (default: streamable-http).")
    args = parser.parse_args()

    # Initialize FastMCP with host and port settings
    mcp = FastMCP(
        "Database Analyst (SQLite Read-Only)", 
        json_response=True,
        stateless_http=False,  # Enable stateful HTTP mode to keep sessions alive
        host=args.host,
        port=args.port
    )
    
    # Register tools with the initialized mcp instance
    @mcp.tool()
    def list_tables(db_path: str) -> list[str]:
        """
        List user tables in the SQLite database (read-only).
        Args:
          db_path: Path to SQLite .db file (local). Example: data/shop.db
        """
        con = _connect_ro(db_path)
        try:
            rows = con.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            return [r["name"] for r in rows]
        finally:
            con.close()

    @mcp.tool()
    def run_sql_query(db_path: str, query: str) -> dict[str, Any]:
        """
        Run a read-only SQL query against SQLite and return rows + columns.
        Args:
          db_path: Path to SQLite .db file.
          query: SQL (read-only).
        """
        try:
            ensure_read_only(query)
        except Exception as e:
            return {"ok": False, "error": f"SQL rejected by read-only guard: {e}"}

        con = _connect_ro(db_path)
        try:
            cur = con.execute(query)
            cols = [d[0] for d in (cur.description or [])]
            rows = cur.fetchall()
            data = [dict(r) for r in rows]
            return {"ok": True, "columns": cols, "rows": data, "row_count": len(data)}
        except sqlite3.Error as e:
            return {"ok": False, "error": f"SQLite error: {e}"}
        finally:
            con.close()

    # Run server with selected transport
    if args.stdio:
        mcp.run(transport="stdio")
    else:
        print(f"Starting MCP server on {args.host}:{args.port} with {args.transport} transport...")
        mcp.run(transport=args.transport)


if __name__ == "__main__":
    main()
