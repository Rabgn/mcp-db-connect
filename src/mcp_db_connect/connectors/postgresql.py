from .base import BaseConnector


class PostgreSQLConnector(BaseConnector):
    """PostgreSQL connector using psycopg2.

    Requires: pip install psycopg2-binary
    Connection string: postgresql://user:password@host:port/database
    Or set env vars: PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE
    """

    def __init__(self):
        self.connection = None

    def connect(self, connection_string: str) -> None:
        import psycopg2
        import psycopg2.extras

        if connection_string.startswith("postgresql://") or connection_string.startswith("postgres://"):
            import os
            from urllib.parse import urlparse
            url = urlparse(connection_string)
            kwargs = {
                "host": url.hostname or "localhost",
                "port": url.port or 5432,
                "user": url.username or os.environ.get("PGUSER", "postgres"),
                "password": url.password or "",
                "dbname": url.path.lstrip("/") or os.environ.get("PGDATABASE", "postgres"),
            }
        else:
            import os
            kwargs = {
                "host": os.environ.get("PGHOST", "localhost"),
                "port": int(os.environ.get("PGPORT", "5432")),
                "user": os.environ.get("PGUSER", "postgres"),
                "password": os.environ.get("PGPASSWORD", ""),
                "dbname": os.environ.get("PGDATABASE", "postgres"),
            }

        self.connection = psycopg2.connect(**kwargs)

    def list_databases(self) -> list[str]:
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT datname FROM pg_database WHERE datistemplate = false ORDER BY datname"
        )
        return [row[0] for row in cursor.fetchall()]

    def list_tables(self, database: str | None = None, schema: str | None = None) -> list[dict]:
        schema_filter = schema or "public"
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT table_name, table_type FROM information_schema.tables "
            "WHERE table_schema = %s ORDER BY table_name",
            (schema_filter,),
        )
        return [{"name": row[0], "type": row[1]} for row in cursor.fetchall()]

    def describe_table(self, table: str, database: str | None = None,
                       schema: str | None = None) -> list[dict]:
        schema_filter = schema or "public"
        cursor = self.connection.cursor()
        cursor.execute(
            "SELECT column_name, data_type, is_nullable, column_default, "
            "character_maximum_length, ordinal_position "
            "FROM information_schema.columns "
            "WHERE table_schema = %s AND table_name = %s "
            "ORDER BY ordinal_position",
            (schema_filter, table),
        )
        return [
            {
                "name": row[0],
                "type": row[1],
                "nullable": row[2] == "YES",
                "default": row[3],
                "max_length": row[4],
                "position": row[5],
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
