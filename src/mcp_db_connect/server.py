"""MCP Database Connect Server

Exposes 5 tools for database interaction:
- list_databases: List all accessible databases
- list_tables: List all tables in a database
- describe_table: Show table schema (columns, types, keys)
- run_query: Execute read-only SQL query
- run_write: Execute write SQL query (explicit user intent required)
"""

from mcp.server.fastmcp import FastMCP
from .connectors.sqlite import SQLiteConnector
from .safety import validate_query, sanitize_for_log
from .config import resolve_connection
from .formatters import format_table, format_json, format_schema_info

import logging

# Configure logging to stderr (safe for MCP stdio transport)
logging.basicConfig(
    level=logging.INFO,
    format="[db-connect] %(levelname)s %(message)s",
    # Force stderr
    stream=None,
)

mcp = FastMCP("db-connect")

# Store active connections (keyed by connection_string_hash for reuse)
_connections: dict[str, object] = {}


def _get_sqlite_conn(path: str):
    """Get or create a SQLite connection."""
    key = f"sqlite:{path}"
    if key not in _connections:
        conn = SQLiteConnector()
        conn.connect(path)
        _connections[key] = conn
    return _connections[key]


def _get_mysql_conn(connection_string: str):
    """Get or create a MySQL connection."""
    key = f"mysql:{connection_string}"
    if key not in _connections:
        from .connectors.mysql import MySQLConnector
        conn = MySQLConnector()
        conn.connect(connection_string)
        _connections[key] = conn
    return _connections[key]


def _get_pg_conn(connection_string: str):
    """Get or create a PostgreSQL connection."""
    key = f"pg:{connection_string}"
    if key not in _connections:
        from .connectors.postgresql import PostgreSQLConnector
        conn = PostgreSQLConnector()
        conn.connect(connection_string)
        _connections[key] = conn
    return _connections[key]


def _get_conn(conn_type: str, connection_string: str):
    """Dispatch to the correct connector based on type."""
    conn_type = conn_type.lower()
    if conn_type == "sqlite":
        return _get_sqlite_conn(connection_string)
    elif conn_type in ("mysql", "mariadb"):
        return _get_mysql_conn(connection_string)
    elif conn_type in ("postgresql", "postgres", "pg"):
        return _get_pg_conn(connection_string)
    else:
        raise ValueError(f"Unsupported database type: {conn_type}. Supported: sqlite, mysql, postgresql")


@mcp.tool()
def list_databases(connection_type: str, connection_string: str) -> str:
    """List all accessible databases for a connection.

    For SQLite, returns the database file path.
    For MySQL/PostgreSQL, queries SHOW DATABASES or equivalent.

    Args:
        connection_type: Database type. One of: sqlite, mysql, postgresql.
        connection_string: Connection reference.
            - SQLite: file path, ':memory:', or 'sqlite:///path/to/db'
            - MySQL/PostgreSQL: 'mysql://user:pass@host:port/db' or a named connection from .dbconnect.json
    """
    try:
        conn = _get_conn(connection_type, connection_string)
        databases = conn.list_databases()
        return "\n".join(f"• {db}" for db in databases)
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def list_tables(connection_type: str, connection_string: str,
                database: str | None = None, schema: str | None = None) -> str:
    """List all tables and views in a database.

    Args:
        connection_type: One of: sqlite, mysql, postgresql.
        connection_string: Connection reference (see list_databases).
        database: Database name (optional for MySQL/PostgreSQL).
        schema: Schema name (optional, defaults to public for PostgreSQL).
    """
    try:
        conn = _get_conn(connection_type, connection_string)
        tables = conn.list_tables(database=database, schema=schema)
        if not tables:
            return "(no tables found)"
        return format_schema_info(tables)
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def describe_table(table_name: str, connection_type: str, connection_string: str,
                   database: str | None = None, schema: str | None = None) -> str:
    """Describe a table's schema: column names, types, nullable, keys, defaults.

    Args:
        table_name: Name of the table to describe.
        connection_type: One of: sqlite, mysql, postgresql.
        connection_string: Connection reference.
        database: Database name (optional).
        schema: Schema name (optional).
    """
    try:
        conn = _get_conn(connection_type, connection_string)
        columns = conn.describe_table(table_name, database=database, schema=schema)
        if not columns:
            return f"Table '{table_name}' not found or has no columns."
        return format_schema_info(columns)
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def run_query(query: str, connection_type: str, connection_string: str,
              params: list | None = None, database: str | None = None,
              output_format: str = "table") -> str:
    """Execute a read-only SQL query (SELECT, WITH, EXPLAIN, SHOW, PRAGMA).

    Write operations (INSERT, UPDATE, DELETE, CREATE, DROP, ALTER) are blocked.
    Use 'run_write' tool for write operations.

    Args:
        query: SQL query string. Use ? placeholders for parameterized queries.
        connection_type: One of: sqlite, mysql, postgresql.
        connection_string: Connection reference.
        params: Optional list of parameter values for ? placeholders.
        database: Database name (optional for MySQL/PostgreSQL).
        output_format: "table" (ASCII table, default) or "json" (JSON array).
    """
    # Safety check
    is_safe, reason = validate_query(query)
    if not is_safe:
        return f"🚫 BLOCKED: {reason}"

    try:
        conn = _get_conn(connection_type, connection_string)
        columns, rows = conn.execute_query(query, params)

        if not columns:
            return f"Query executed successfully. {len(rows)} row(s) affected."

        if output_format == "json":
            return format_json(columns, rows)
        else:
            return format_table(columns, rows)
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def run_write(query: str, connection_type: str, connection_string: str,
              params: list | None = None, database: str | None = None) -> str:
    """Execute a write SQL query (INSERT, UPDATE, DELETE, CREATE, DROP, ALTER).

    WARNING: This modifies data. Use with caution.
    All write operations are logged for audit.

    Args:
        query: SQL query string. Use ? placeholders for parameterized queries.
        connection_type: One of: sqlite, mysql, postgresql.
        connection_string: Connection reference.
        params: Optional list of parameter values for ? placeholders.
        database: Database name (optional for MySQL/PostgreSQL).
    """
    try:
        conn = _get_conn(connection_type, connection_string)
        logging.warning(f"WRITE OPERATION: {sanitize_for_log(query, 500)}")
        rowcount = conn.execute_write(query, params)
        return f"✅ Write executed. {rowcount} row(s) affected."
    except Exception as e:
        return f"Error: {str(e)}"


def main():
    """Entry point for MCP stdio transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
