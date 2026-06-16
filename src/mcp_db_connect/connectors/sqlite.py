import sqlite3
from .base import BaseConnector


class SQLiteConnector(BaseConnector):
    """SQLite connector using Python stdlib sqlite3."""

    def __init__(self):
        self.connection: sqlite3.Connection | None = None
        self.path: str = ""

    def connect(self, connection_string: str) -> None:
        self.path = connection_string
        self.connection = sqlite3.connect(connection_string)
        self.connection.row_factory = sqlite3.Row

    def list_databases(self) -> list[str]:
        # SQLite only has one database per file
        return [self.path or ":memory:"]

    def list_tables(self, database: str | None = None, schema: str | None = None) -> list[dict]:
        cursor = self.connection.execute(
            "SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') ORDER BY name"
        )
        return [{"name": row["name"], "type": row["type"]} for row in cursor.fetchall()]

    def describe_table(self, table: str, database: str | None = None,
                       schema: str | None = None) -> list[dict]:
        cursor = self.connection.execute(f"PRAGMA table_info('{table}')")
        return [
            {
                "cid": row["cid"],
                "name": row["name"],
                "type": row["type"],
                "nullable": not row["notnull"],
                "default": row["dflt_value"],
                "primary_key": bool(row["pk"]),
            }
            for row in cursor.fetchall()
        ]

    def execute_query(self, query: str, params: list | None = None) -> tuple[list[str], list[list]]:
        if params:
            cursor = self.connection.execute(query, params)
        else:
            cursor = self.connection.execute(query)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = [list(row) for row in cursor.fetchall()]
        return columns, rows

    def execute_write(self, query: str, params: list | None = None) -> int:
        if params:
            cursor = self.connection.execute(query, params)
        else:
            cursor = self.connection.execute(query)
        self.connection.commit()
        return cursor.rowcount

    def close(self) -> None:
        if self.connection:
            self.connection.close()
            self.connection = None
