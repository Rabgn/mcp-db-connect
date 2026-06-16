def format_table(columns: list[str], rows: list[list], max_rows: int = 50) -> str:
    """Format query results as an ASCII table."""
    if not columns:
        return "(empty result set)"

    # Determine column widths
    widths = [len(col) for col in columns]
    for row in rows:
        for i, cell in enumerate(row):
            cell_str = str(cell) if cell is not None else "NULL"
            widths[i] = max(widths[i], len(cell_str))

    # Build separator
    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    # Build header
    header = "|" + "|".join(f" {col.ljust(widths[i])} " for i, col in enumerate(columns)) + "|"

    # Build rows
    lines = [sep, header, sep]
    shown_rows = rows[:max_rows]
    for row in shown_rows:
        cells = []
        for i, cell in enumerate(row):
            cell_str = str(cell) if cell is not None else "NULL"
            cells.append(f" {cell_str.ljust(widths[i])} ")
        lines.append("|" + "|".join(cells) + "|")
    lines.append(sep)

    # Add summary
    total = len(rows)
    shown = len(shown_rows)
    lines.append(f"{total} row(s) returned")
    if total > max_rows:
        lines.append(f"⚠ Only showing first {max_rows} rows. Add LIMIT/OFFSET to paginate.")

    return "\n".join(lines)


def format_json(columns: list[str], rows: list[list]) -> str:
    """Format query results as JSON array of objects."""
    import json
    result = []
    for row in rows:
        obj = {}
        for i, col in enumerate(columns):
            obj[col] = row[i] if i < len(row) else None
        result.append(obj)
    return json.dumps(result, ensure_ascii=False, indent=2, default=str)


def format_schema_info(rows: list[dict]) -> str:
    """Format table/column metadata as a readable table."""
    if not rows:
        return "(no results)"

    keys = list(rows[0].keys())
    values = [[row.get(k, "") for k in keys] for row in rows]
    return format_table(keys, values)
