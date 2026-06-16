from .base import BaseConnector


class MySQLConnector(BaseConnector):
    """MySQL connector using pymysql.

    Requires: pip install pymysql
    Connection string: mysql://user:password@host:port/database
    Or set env vars: MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
    """

    def __init__(self):
        self.connection = None
        self._database = ""

    def connect(self, connection_string: str) -> None:
        import pymysql

        # Parse connection string or use env vars
        if connection_string.startswith("mysql://"):
            from urllib.parse import urlparse
            url = urlparse(connection_string)
            kwargs = {
                "host": url.hostname or "localhost",
                "port": url.port or 3306,
                "user": url.username or "root",
                "password": url.password or "",
                "database": url.path.lstrip("/") or "",
            }
        else:
            import os
            kwargs = {
                "host": os.environ.get("MYSQL_HOST", "localhost"),
                "port": int(os.environ.get("MYSQL_PORT", "3306")),
                "user": os.environ.get("MYSQL_USER", "root"),
                "password": os.environ.get("MYSQL_PASSWORD", ""),
                "database": os.environ.get("MYSQL_DATABASE", ""),
            }

        self._database = kwargs.pop("database", "")
        self.connection = pymysql.connect(**kwargs)

    def list_databases(self) -> list[str]:
        cursor = self.connection.cursor()
        cursor.execute("SHOW DATABASES")
        return [row[0] for row in cursor.fetchall()]

    def list_tables(self, database: str | None = None, schema: str | None = None) -> list[dict]:
        db = database or self._database
        cursor = self.connection.cursor()
        cursor.execute(f"SHOW TABLES FROM `{db}`")
        return [{"name": row[0], "type": "table"} for row in cursor.fetchall()]

    def describe_table(self, table: str, database: str | None = None,
                       schema: str | None = None) -> list[dict]:
        db = database or self._database
        cursor = self.connection.cursor()
        cursor.execute(f"DESCRIBE `{db}`.`{table}`")
        return [
            {
                "name": row[0],
                "type": row[1],
                "nullable": row[2] == "YES",
                "key": row[3],
                "default": row[4],
                "extra": row[5] if len(row) > 5 else "",
            }
            for row in cursor.fetchall()
        ]

    def execute_query(self, query: str, params: list | None = None) -> tuple[list[str], list[list]]:
        cursor = self.connection.cursor()
        cursor.execute(query, params or [])
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = [list(row) for row in cursor.fetchall()]
        return columns, rows

    def execute_write(self, query: str, params: list | None = None) -> int:
        cursor = self.connection.cursor()
        cursor.execute(query, params or [])
        self.connection.commit()
        return cursor.rowcount

    def close(self) -> None:
        if self.connection:
            self.connection.close()
            self.connection = None
