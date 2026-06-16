from abc import ABC, abstractmethod


class BaseConnector(ABC):
    """Abstract base for all database connectors."""

    @abstractmethod
    def connect(self, connection_string: str) -> None:
        """Establish connection. connection_string format depends on connector."""
        ...

    @abstractmethod
    def list_databases(self) -> list[str]:
        """Return list of accessible database names."""
        ...

    @abstractmethod
    def list_tables(self, database: str | None = None, schema: str | None = None) -> list[dict]:
        """Return list of tables with metadata."""
        ...

    @abstractmethod
    def describe_table(self, table: str, database: str | None = None,
                       schema: str | None = None) -> list[dict]:
        """Return column info: name, type, nullable, key."""
        ...

    @abstractmethod
    def execute_query(self, query: str, params: list | None = None) -> tuple[list[str], list[list]]:
        """Execute a read query. Returns (column_names, rows)."""
        ...

    @abstractmethod
    def execute_write(self, query: str, params: list | None = None) -> int:
        """Execute a write query. Returns rowcount."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Close the connection."""
        ...
