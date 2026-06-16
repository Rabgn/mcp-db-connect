import json
import os
from pathlib import Path


CONFIG_FILE_NAME = ".dbconnect.json"


def find_config_file(start_dir: str | None = None) -> str | None:
    """Search upward for .dbconnect.json starting from start_dir (or cwd)."""
    current = Path(start_dir) if start_dir else Path.cwd()
    for parent in [current, *current.parents]:
        config_path = parent / CONFIG_FILE_NAME
        if config_path.exists():
            return str(config_path)
    return None


def resolve_env(value: str) -> str:
    """Resolve ${VAR_NAME} placeholders in a string from environment variables."""
    import re
    pattern = re.compile(r"\$\{(\w+)\}")

    def replacer(match):
        var_name = match.group(1)
        env_val = os.environ.get(var_name, "")
        if not env_val:
            raise ValueError(
                f"Environment variable '{var_name}' not set but required in config."
            )
        return env_val
    return pattern.sub(replacer, value)


def load_config(start_dir: str | None = None) -> dict | None:
    """Load .dbconnect.json configuration."""
    config_path = find_config_file(start_dir)
    if not config_path:
        return None
    with open(config_path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    # Resolve env vars in connection configs
    if "connections" in raw:
        for name, conn in raw["connections"].items():
            for key, value in conn.items():
                if isinstance(value, str) and "${" in value:
                    conn[key] = resolve_env(value)
    return raw


def get_connection_config(name: str, start_dir: str | None = None) -> dict | None:
    """Get a specific named connection from config."""
    config = load_config(start_dir)
    if not config or "connections" not in config:
        return None
    return config["connections"].get(name)


def parse_inline_connection(connection_string: str) -> dict:
    """Parse inline connection string like 'sqlite:///path/to/db' or 'mysql://user:pass@host/db'."""
    if connection_string in (":memory:", ":memory:"):
        return {"type": "sqlite", "path": ":memory:"}

    if connection_string.startswith("sqlite:///"):
        return {"type": "sqlite", "path": connection_string[len("sqlite:///"):]}

    if connection_string.startswith("sqlite://"):
        return {"type": "sqlite", "path": connection_string[len("sqlite://"):]}

    # For other types, return as-is for connector to handle
    return {"type": "inline", "connection_string": connection_string}


def resolve_connection(connection_string: str, start_dir: str | None = None) -> dict:
    """
    Resolve a connection reference. Tries in order:
    1. Named connection from .dbconnect.json
    2. Inline connection string
    """
    # Try named connection
    config = get_connection_config(connection_string, start_dir)
    if config:
        return config

    # Try inline
    return parse_inline_connection(connection_string)
