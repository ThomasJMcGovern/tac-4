"""
Configuration constants for file processing.

This module contains configurable values used across file processing operations,
particularly for flattening nested JSON structures in JSONL and JSON files.
"""

# Delimiter used to flatten nested object fields
# Example: {"user": {"name": "Alice"}} becomes {"user__name": "Alice"}
NESTED_FIELD_DELIMITER = "__"

# Delimiter used to append list/array item indices
# Example: {"tags": ["admin", "user"]} becomes {"tags_0": "admin", "tags_1": "user"}
LIST_INDEX_DELIMITER = "_"
