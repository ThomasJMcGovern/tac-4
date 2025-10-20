import json
import pandas as pd
import sqlite3
import io
import re
from typing import Dict, Any, List, Set
from .sql_security import (
    execute_query_safely,
    validate_identifier,
    SQLSecurityError
)
from .constants import NESTED_FIELD_DELIMITER, LIST_INDEX_DELIMITER

def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name for SQLite by removing/replacing bad characters
    and validating against SQL injection
    """
    # Remove file extension if present
    if '.' in table_name:
        table_name = table_name.rsplit('.', 1)[0]
    
    # Replace bad characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)
    
    # Ensure it starts with a letter or underscore
    if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
        sanitized = '_' + sanitized
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'table'
    
    # Validate the sanitized name
    try:
        validate_identifier(sanitized, "table")
    except SQLSecurityError:
        # If validation fails, use a safe default
        sanitized = f"table_{hash(table_name) % 100000}"
    
    return sanitized

def convert_csv_to_sqlite(csv_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert CSV file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(io.BytesIO(csv_content))
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting CSV to SQLite: {str(e)}")

def convert_json_to_sqlite(json_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSON file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Parse JSON
        data = json.loads(json_content.decode('utf-8'))
        
        # Ensure it's a list of objects
        if not isinstance(data, list):
            raise ValueError("JSON must be an array of objects")
        
        if not data:
            raise ValueError("JSON array is empty")
        
        # Convert to pandas DataFrame
        df = pd.DataFrame(data)
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting JSON to SQLite: {str(e)}")

def flatten_json_object(obj: Any, parent_key: str = '', separator: str = NESTED_FIELD_DELIMITER) -> Dict[str, Any]:
    """
    Recursively flatten a nested JSON object.

    Nested objects are flattened using the NESTED_FIELD_DELIMITER.
    Lists/arrays are flattened by appending index notation using LIST_INDEX_DELIMITER.

    Examples:
        {"user": {"name": "Alice", "age": 30}}
        -> {"user__name": "Alice", "user__age": 30}

        {"tags": ["admin", "user"]}
        -> {"tags_0": "admin", "tags_1": "user"}

        {"user": {"address": {"city": "NYC", "zip": "10001"}}}
        -> {"user__address__city": "NYC", "user__address__zip": "10001"}

    Args:
        obj: The object to flatten (can be dict, list, or primitive type)
        parent_key: The parent key path (used in recursion)
        separator: The delimiter to use for nested keys (default: NESTED_FIELD_DELIMITER)

    Returns:
        A flattened dictionary with all nested structures converted to top-level keys
    """
    items = []

    if isinstance(obj, dict):
        for key, value in obj.items():
            # Clean the key to be SQL-safe
            clean_key = str(key).lower().replace(' ', '_').replace('-', '_')
            new_key = f"{parent_key}{separator}{clean_key}" if parent_key else clean_key

            if isinstance(value, dict):
                # Recursively flatten nested dictionaries
                items.extend(flatten_json_object(value, new_key, separator).items())
            elif isinstance(value, list):
                # Flatten lists by appending index notation
                for i, item in enumerate(value):
                    list_key = f"{new_key}{LIST_INDEX_DELIMITER}{i}"
                    if isinstance(item, (dict, list)):
                        # Recursively flatten complex list items
                        items.extend(flatten_json_object(item, list_key, separator).items())
                    else:
                        # Store primitive list items directly
                        items.append((list_key, item))
            else:
                # Store primitive values directly
                items.append((new_key, value))
    elif isinstance(obj, list):
        # Handle case where obj itself is a list
        for i, item in enumerate(obj):
            list_key = f"{parent_key}{LIST_INDEX_DELIMITER}{i}" if parent_key else f"item{LIST_INDEX_DELIMITER}{i}"
            if isinstance(item, (dict, list)):
                items.extend(flatten_json_object(item, list_key, separator).items())
            else:
                items.append((list_key, item))
    else:
        # Handle primitive types at the root
        if parent_key:
            items.append((parent_key, obj))

    return dict(items)

def discover_jsonl_schema(jsonl_content: bytes) -> Set[str]:
    """
    Analyze all records in a JSONL file to discover the complete schema.

    This function reads through the entire JSONL file and collects all possible
    field names across all records. This is necessary because JSONL files can have
    varying schemas where different records contain different fields.

    Args:
        jsonl_content: The raw bytes content of the JSONL file

    Returns:
        A set of all unique field names found across all records (after flattening)

    Raises:
        ValueError: If the file is empty or contains no valid JSON lines
    """
    all_fields: Set[str] = set()
    valid_lines = 0

    # Decode content and process line by line
    content_str = jsonl_content.decode('utf-8')
    lines = content_str.strip().split('\n')

    for line_num, line in enumerate(lines, 1):
        # Skip empty lines
        line = line.strip()
        if not line:
            continue

        try:
            # Parse JSON line
            record = json.loads(line)
            valid_lines += 1

            # Flatten the record and collect field names
            flattened = flatten_json_object(record)
            all_fields.update(flattened.keys())

        except json.JSONDecodeError as e:
            # Log warning but continue processing other lines
            print(f"Warning: Skipping malformed JSON at line {line_num}: {str(e)}")
            continue

    if valid_lines == 0:
        raise ValueError("JSONL file contains no valid JSON records")

    return all_fields

def convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSONL file content to SQLite table.

    JSONL (JSON Lines) format contains one JSON object per line. This function:
    1. Discovers all possible fields across all records
    2. Flattens nested objects and arrays using configured delimiters
    3. Creates a SQLite table with all discovered fields
    4. Inserts all records with proper null handling for missing fields

    Args:
        jsonl_content: The raw bytes content of the JSONL file
        table_name: The desired name for the SQLite table

    Returns:
        A dictionary containing:
            - table_name: The sanitized table name used
            - schema: Dictionary mapping column names to their SQLite types
            - row_count: Number of rows inserted
            - sample_data: List of up to 5 sample records

    Raises:
        Exception: If there are errors during file processing or table creation
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)

        # Discover complete schema across all records
        all_fields = discover_jsonl_schema(jsonl_content)

        # Parse and flatten all records
        records = []
        content_str = jsonl_content.decode('utf-8')
        lines = content_str.strip().split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            try:
                record = json.loads(line)
                flattened = flatten_json_object(record)

                # Ensure all fields are present (fill missing with None)
                complete_record = {field: flattened.get(field, None) for field in all_fields}
                records.append(complete_record)

            except json.JSONDecodeError:
                # Skip malformed lines (already warned in schema discovery)
                continue

        if not records:
            raise ValueError("No valid records found in JSONL file")

        # Convert to pandas DataFrame
        df = pd.DataFrame(records)

        # Clean column names (already cleaned during flattening, but ensure consistency)
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]

        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")

        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()

        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type

        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]

        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]

        conn.close()

        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }

    except Exception as e:
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")