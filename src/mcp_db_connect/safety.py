ALLOWED_READ_KEYWORDS = {
    "SELECT", "WITH", "EXPLAIN", "DESCRIBE", "SHOW", "PRAGMA",
    "DESC", "ANALYZE", "EXPLAIN QUERY PLAN",
}


def is_read_only(query: str) -> bool:
    """Check if query is read-only based on first keyword."""
    stripped = query.strip()
    if not stripped:
        return True

    # Get the first word (case-insensitive)
    first_word = stripped.split(None, 1)[0].upper()

    # Handle multi-word keywords like "EXPLAIN QUERY PLAN"
    first_two = " ".join(stripped.split(None, 2)[:2]).upper() if len(stripped.split(None, 2)) >= 2 else ""

    if first_word in ALLOWED_READ_KEYWORDS:
        return True
    if first_two in ALLOWED_READ_KEYWORDS:
        return True

    return False


def validate_query(query: str) -> tuple[bool, str]:
    """Validate query. Returns (is_safe, reason)."""
    if is_read_only(query):
        return True, ""
    return False, (
        "Query appears to be a write operation. "
        "Use 'run_write' tool for INSERT/UPDATE/DELETE/CREATE/DROP/ALTER statements. "
        "Read-only queries allowed: SELECT, WITH, EXPLAIN, DESCRIBE, SHOW, PRAGMA."
    )


def sanitize_for_log(query: str, max_len: int = 200) -> str:
    """Truncate and clean query for safe logging."""
    return query.strip()[:max_len] + ("..." if len(query) > max_len else "")
