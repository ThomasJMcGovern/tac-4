import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import (
    convert_csv_to_sqlite,
    convert_json_to_sqlite,
    convert_jsonl_to_sqlite,
    flatten_json_object,
    discover_jsonl_schema
)
from core.constants import NESTED_FIELD_DELIMITER, LIST_INDEX_DELIMITER


@pytest.fixture
def test_db():
    """Create an in-memory test database"""
    # Create in-memory database
    conn = sqlite3.connect(':memory:')
    
    # Patch the database connection to use our in-memory database
    with patch('core.file_processor.sqlite3.connect') as mock_connect:
        mock_connect.return_value = conn
        yield conn
    
    conn.close()


@pytest.fixture
def test_assets_dir():
    """Get the path to test assets directory"""
    return Path(__file__).parent.parent / "assets"


class TestFileProcessor:
    
    def test_convert_csv_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real CSV file
        csv_file = test_assets_dir / "test_users.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 4  # 4 users in test file
        assert len(result['sample_data']) <= 5  # Should return up to 5 samples
        
        # Verify schema has expected columns (cleaned names)
        assert 'name' in result['schema']
        assert 'age' in result['schema'] 
        assert 'city' in result['schema']
        assert 'email' in result['schema']
        
        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['age'] == 25
        assert john_data['city'] == 'New York'
        assert john_data['email'] == 'john@example.com'
    
    def test_convert_csv_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Test column name cleaning with real file
        csv_file = test_assets_dir / "column_names.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "test_users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify columns were cleaned in the schema
        assert 'full_name' in result['schema']
        assert 'birth_date' in result['schema']
        assert 'email_address' in result['schema']
        assert 'phone_number' in result['schema']
        
        # Verify sample data has cleaned column names and actual content
        sample = result['sample_data'][0]
        assert 'full_name' in sample
        assert 'birth_date' in sample
        assert 'email_address' in sample
        assert sample['full_name'] == 'John Doe'
        assert sample['birth_date'] == '1990-01-15'
    
    def test_convert_csv_to_sqlite_with_inconsistent_data(self, test_db, test_assets_dir):
        # Test with CSV that has inconsistent row lengths - should raise error
        csv_file = test_assets_dir / "invalid.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "inconsistent_table"
        
        # Pandas will fail on inconsistent CSV data
        with pytest.raises(Exception) as exc_info:
            convert_csv_to_sqlite(csv_data, table_name)
        
        assert "Error converting CSV to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSON file
        json_file = test_assets_dir / "test_products.json"
        with open(json_file, 'rb') as f:
            json_data = f.read()
        
        table_name = "products"
        result = convert_json_to_sqlite(json_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 3  # 3 products in test file
        assert len(result['sample_data']) == 3
        
        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'in_stock' in result['schema']
        
        # Verify sample data structure and content
        laptop_data = next((item for item in result['sample_data'] if item['name'] == 'Laptop'), None)
        assert laptop_data is not None
        assert laptop_data['price'] == 999.99
        assert laptop_data['category'] == 'Electronics'
        assert laptop_data['in_stock'] == True
    
    def test_convert_json_to_sqlite_invalid_json(self):
        # Test with invalid JSON
        json_data = b'invalid json'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "Error converting JSON to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_not_array(self):
        # Test with JSON that's not an array
        json_data = b'{"name": "John", "age": 25}'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "JSON must be an array of objects" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_empty_array(self):
        # Test with empty JSON array
        json_data = b'[]'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)

        assert "JSON array is empty" in str(exc_info.value)


class TestJSONLFlattening:
    """Tests for flatten_json_object() function"""

    def test_flatten_simple_nested_object(self):
        """Test flattening a simple nested object"""
        obj = {"user": {"name": "Alice", "age": 30}}
        result = flatten_json_object(obj)

        assert f"user{NESTED_FIELD_DELIMITER}name" in result
        assert f"user{NESTED_FIELD_DELIMITER}age" in result
        assert result[f"user{NESTED_FIELD_DELIMITER}name"] == "Alice"
        assert result[f"user{NESTED_FIELD_DELIMITER}age"] == 30

    def test_flatten_array(self):
        """Test flattening an array/list"""
        obj = {"tags": ["admin", "user"]}
        result = flatten_json_object(obj)

        assert f"tags{LIST_INDEX_DELIMITER}0" in result
        assert f"tags{LIST_INDEX_DELIMITER}1" in result
        assert result[f"tags{LIST_INDEX_DELIMITER}0"] == "admin"
        assert result[f"tags{LIST_INDEX_DELIMITER}1"] == "user"

    def test_flatten_deeply_nested_object(self):
        """Test flattening objects nested 3+ levels deep"""
        obj = {
            "user": {
                "profile": {
                    "address": {
                        "city": "NYC",
                        "zip": "10001"
                    }
                }
            }
        }
        result = flatten_json_object(obj)

        expected_city_key = f"user{NESTED_FIELD_DELIMITER}profile{NESTED_FIELD_DELIMITER}address{NESTED_FIELD_DELIMITER}city"
        expected_zip_key = f"user{NESTED_FIELD_DELIMITER}profile{NESTED_FIELD_DELIMITER}address{NESTED_FIELD_DELIMITER}zip"

        assert expected_city_key in result
        assert expected_zip_key in result
        assert result[expected_city_key] == "NYC"
        assert result[expected_zip_key] == "10001"

    def test_flatten_mixed_types(self):
        """Test flattening with mixed nested objects and arrays"""
        obj = {
            "id": 1,
            "user": {"name": "Alice"},
            "tags": ["admin", "user"]
        }
        result = flatten_json_object(obj)

        assert "id" in result
        assert f"user{NESTED_FIELD_DELIMITER}name" in result
        assert f"tags{LIST_INDEX_DELIMITER}0" in result
        assert f"tags{LIST_INDEX_DELIMITER}1" in result

    def test_flatten_empty_object(self):
        """Test flattening an empty object"""
        obj = {}
        result = flatten_json_object(obj)
        assert result == {}

    def test_flatten_null_values(self):
        """Test flattening objects with null/None values"""
        obj = {"name": "Alice", "age": None, "city": "NYC"}
        result = flatten_json_object(obj)

        assert "name" in result
        assert "age" in result
        assert result["age"] is None

    def test_flatten_empty_array(self):
        """Test flattening an empty array"""
        obj = {"tags": []}
        result = flatten_json_object(obj)
        # Empty arrays should not create any keys
        assert "tags" not in result or len([k for k in result if k.startswith("tags")]) == 0

    def test_flatten_objects_in_arrays(self):
        """Test flattening arrays containing objects"""
        obj = {
            "users": [
                {"name": "Alice", "age": 30},
                {"name": "Bob", "age": 25}
            ]
        }
        result = flatten_json_object(obj)

        assert f"users{LIST_INDEX_DELIMITER}0{NESTED_FIELD_DELIMITER}name" in result
        assert f"users{LIST_INDEX_DELIMITER}0{NESTED_FIELD_DELIMITER}age" in result
        assert f"users{LIST_INDEX_DELIMITER}1{NESTED_FIELD_DELIMITER}name" in result
        assert result[f"users{LIST_INDEX_DELIMITER}0{NESTED_FIELD_DELIMITER}name"] == "Alice"
        assert result[f"users{LIST_INDEX_DELIMITER}1{NESTED_FIELD_DELIMITER}name"] == "Bob"

    def test_flatten_key_cleaning(self):
        """Test that keys are properly cleaned (lowercase, underscores)"""
        obj = {"User Name": "Alice", "Email-Address": "alice@example.com"}
        result = flatten_json_object(obj)

        assert "user_name" in result
        assert "email_address" in result


class TestJSONLSchemaDiscovery:
    """Tests for discover_jsonl_schema() function"""

    def test_discover_consistent_schema(self):
        """Test schema discovery with consistent structure"""
        jsonl_data = b'{"id": 1, "name": "Alice"}\n{"id": 2, "name": "Bob"}'
        schema = discover_jsonl_schema(jsonl_data)

        assert "id" in schema
        assert "name" in schema
        assert len(schema) == 2

    def test_discover_varying_schema(self):
        """Test schema discovery with varying fields across records"""
        jsonl_data = b'{"id": 1, "name": "Alice"}\n{"id": 2, "email": "bob@example.com"}\n{"id": 3, "name": "Charlie", "age": 30}'
        schema = discover_jsonl_schema(jsonl_data)

        assert "id" in schema
        assert "name" in schema
        assert "email" in schema
        assert "age" in schema
        assert len(schema) == 4

    def test_discover_nested_schema(self):
        """Test schema discovery with nested objects"""
        jsonl_data = b'{"id": 1, "user": {"name": "Alice", "age": 30}}\n{"id": 2, "user": {"name": "Bob"}}'
        schema = discover_jsonl_schema(jsonl_data)

        assert "id" in schema
        assert f"user{NESTED_FIELD_DELIMITER}name" in schema
        assert f"user{NESTED_FIELD_DELIMITER}age" in schema

    def test_discover_schema_with_arrays(self):
        """Test schema discovery with arrays"""
        jsonl_data = b'{"id": 1, "tags": ["a", "b"]}\n{"id": 2, "tags": ["c"]}'
        schema = discover_jsonl_schema(jsonl_data)

        assert "id" in schema
        assert f"tags{LIST_INDEX_DELIMITER}0" in schema
        assert f"tags{LIST_INDEX_DELIMITER}1" in schema

    def test_discover_schema_with_empty_lines(self):
        """Test schema discovery with empty lines (should be skipped)"""
        jsonl_data = b'{"id": 1, "name": "Alice"}\n\n{"id": 2, "name": "Bob"}\n'
        schema = discover_jsonl_schema(jsonl_data)

        assert "id" in schema
        assert "name" in schema

    def test_discover_schema_malformed_line(self):
        """Test schema discovery with malformed JSON line (should skip)"""
        jsonl_data = b'{"id": 1, "name": "Alice"}\n{invalid json}\n{"id": 2, "name": "Bob"}'
        schema = discover_jsonl_schema(jsonl_data)

        # Should still discover schema from valid lines
        assert "id" in schema
        assert "name" in schema

    def test_discover_schema_empty_file(self):
        """Test schema discovery with empty file"""
        jsonl_data = b''

        with pytest.raises(ValueError) as exc_info:
            discover_jsonl_schema(jsonl_data)

        assert "no valid JSON records" in str(exc_info.value)

    def test_discover_schema_only_invalid_lines(self):
        """Test schema discovery with only invalid lines"""
        jsonl_data = b'{invalid}\n{also invalid}'

        with pytest.raises(ValueError) as exc_info:
            discover_jsonl_schema(jsonl_data)

        assert "no valid JSON records" in str(exc_info.value)


class TestJSONLConversion:
    """Integration tests for convert_jsonl_to_sqlite() function"""

    def test_convert_simple_jsonl(self, test_db, test_assets_dir):
        """Test converting simple flat JSONL file"""
        jsonl_file = test_assets_dir / "test_simple.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "simple_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Verify row count
        assert result['row_count'] == 3

        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'age' in result['schema']

        # Verify sample data
        assert len(result['sample_data']) == 3
        alice_data = next((item for item in result['sample_data'] if item['name'] == 'Alice'), None)
        assert alice_data is not None
        assert alice_data['age'] == 30

    def test_convert_nested_jsonl(self, test_db, test_assets_dir):
        """Test converting JSONL with nested objects and arrays"""
        jsonl_file = test_assets_dir / "test_nested.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "nested_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify row count
        assert result['row_count'] == 3

        # Verify flattened column names exist
        assert 'id' in result['schema']
        assert f"user{NESTED_FIELD_DELIMITER}name" in result['schema']
        assert f"user{NESTED_FIELD_DELIMITER}address{NESTED_FIELD_DELIMITER}city" in result['schema']
        assert f"tags{LIST_INDEX_DELIMITER}0" in result['schema']

        # Verify sample data has flattened structure
        sample = result['sample_data'][0]
        assert 'id' in sample
        assert f"user{NESTED_FIELD_DELIMITER}name" in sample

    def test_convert_varying_schema_jsonl(self, test_db, test_assets_dir):
        """Test converting JSONL with varying schema across records"""
        jsonl_file = test_assets_dir / "test_varying_schema.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "varying_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify row count
        assert result['row_count'] == 3

        # Verify all fields from all records are in schema
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'stock' in result['schema']
        assert 'author' in result['schema']

        # Verify that records with missing fields have None/NULL
        # Record 1 has no stock or author
        record1 = next((item for item in result['sample_data'] if item['id'] == 1), None)
        assert record1 is not None
        # SQLite might return None for NULL values
        assert record1.get('stock') is None or record1.get('stock') == ''

    def test_convert_large_list_jsonl(self, test_db, test_assets_dir):
        """Test converting JSONL with large arrays"""
        jsonl_file = test_assets_dir / "test_large_list.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "large_list_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify row count
        assert result['row_count'] == 3

        # Verify list items are properly indexed
        assert f"roles{LIST_INDEX_DELIMITER}0" in result['schema']
        assert f"roles{LIST_INDEX_DELIMITER}5" in result['schema']  # 6 items in first record

        # Verify sample data
        user_a = next((item for item in result['sample_data'] if item['name'] == 'User A'), None)
        assert user_a is not None
        assert user_a[f"roles{LIST_INDEX_DELIMITER}0"] == "admin"

    def test_convert_jsonl_invalid_data(self):
        """Test converting invalid JSONL data"""
        jsonl_data = b'not valid json'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Error converting JSONL to SQLite" in str(exc_info.value)

    def test_convert_jsonl_empty_file(self):
        """Test converting empty JSONL file"""
        jsonl_data = b''
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Error converting JSONL to SQLite" in str(exc_info.value)

    def test_convert_jsonl_single_record(self, test_db):
        """Test converting JSONL with single record"""
        jsonl_data = b'{"id": 1, "name": "Alice", "age": 30}'
        table_name = "single_record"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert result['row_count'] == 1
        assert len(result['sample_data']) == 1
        assert result['sample_data'][0]['name'] == 'Alice'