# Feature: JSONL File Upload Support

## Feature Description
Add support for uploading JSONL (JSON Lines) files to the Natural Language SQL Interface application. JSONL files contain one JSON object per line and are commonly used for streaming data, logs, and large datasets. This feature will enable users to upload JSONL files alongside the existing CSV and JSON formats, with intelligent field flattening to handle nested objects and arrays. The system will analyze the entire file to discover all possible fields across all records, flatten nested structures using a configurable delimiter (`__`), and handle list items by appending index notation (e.g., `_0`, `_1`).

## User Story
As a data analyst
I want to upload JSONL files with nested structures to the database
So that I can query complex data sources using natural language without manual preprocessing

## Problem Statement
The current application only supports CSV and JSON array uploads, which limits its utility for users working with JSONL format data. JSONL is widely used in data engineering, machine learning, and log aggregation scenarios. Users with JSONL files must manually convert them to supported formats before uploading, creating friction and potential data loss. Additionally, nested JSON structures in existing JSON uploads are not properly handled, limiting the types of data that can be effectively queried.

## Solution Statement
Implement JSONL file parsing and processing functionality that:
1. Reads JSONL files line-by-line to handle large files efficiently
2. Analyzes all records in the file to discover the complete schema (all possible fields)
3. Flattens nested objects using `__` as a delimiter (e.g., `user.address.city` becomes `user__address__city`)
4. Handles nested lists by concatenating with index notation (e.g., `tags[0]` becomes `tags_0`)
5. Stores the delimiter configuration in a constants file for easy maintenance
6. Creates a single SQLite table per JSONL file, similar to CSV and JSON handling
7. Updates the UI to inform users that JSONL files are accepted
8. Includes comprehensive test coverage with sample JSONL files

## Relevant Files
Use these files to implement the feature:

### Backend Core Files
- **`app/server/core/file_processor.py`** - Contains CSV and JSON processing logic. Will add `convert_jsonl_to_sqlite()` function following existing patterns with flattening logic.
- **`app/server/server.py`** - FastAPI endpoint definitions. Will update `/api/upload` endpoint to accept `.jsonl` files and route to new processing function.
- **`app/server/core/data_models.py`** - Pydantic models for API responses. Will verify compatibility with existing `FileUploadResponse` model.

### Frontend Files
- **`app/client/src/main.ts`** - File upload handling and UI logic. Will update file validation to accept `.jsonl` files and update UI messaging.
- **`app/client/src/types.d.ts`** - TypeScript type definitions. Will verify type compatibility for file uploads.
- **`app/client/index.html`** - Main HTML structure. Will update upload modal text to mention JSONL support.

### Testing Files
- **`app/server/tests/core/test_file_processor.py`** - Existing file processor tests. Will add comprehensive test cases for JSONL processing, flattening, and edge cases.
- **`app/server/tests/assets/`** - Test data directory. Will create sample JSONL files for testing various scenarios.

### New Files

#### `app/server/core/constants.py`
New constants file to store configurable values:
- `NESTED_FIELD_DELIMITER = "__"` - Delimiter for flattening nested objects
- `LIST_INDEX_DELIMITER = "_"` - Delimiter for list item indices
- Other future constants for file processing configuration

#### `app/server/tests/assets/test_simple.jsonl`
Simple JSONL test file with flat structure:
```jsonl
{"id": 1, "name": "Alice", "age": 30}
{"id": 2, "name": "Bob", "age": 25}
{"id": 3, "name": "Charlie", "age": 35}
```

#### `app/server/tests/assets/test_nested.jsonl`
JSONL test file with nested objects and arrays:
```jsonl
{"id": 1, "user": {"name": "Alice", "address": {"city": "NYC", "zip": "10001"}}, "tags": ["admin", "active"]}
{"id": 2, "user": {"name": "Bob", "address": {"city": "LA", "zip": "90001"}}, "tags": ["user"]}
{"id": 3, "user": {"name": "Charlie"}, "tags": ["user", "premium", "verified"]}
```

#### `app/server/tests/assets/test_varying_schema.jsonl`
JSONL test file with varying fields across records to test schema discovery:
```jsonl
{"id": 1, "name": "Product A", "price": 99.99, "category": "Electronics"}
{"id": 2, "name": "Product B", "price": 49.99, "stock": 100}
{"id": 3, "name": "Product C", "price": 29.99, "category": "Books", "author": "John Doe", "stock": 50}
```

## Implementation Plan

### Phase 1: Foundation
Create the constants file and establish the flattening utilities that will be shared across file processing functions. This ensures consistency in how nested structures are handled and makes the delimiter configuration easily maintainable.

### Phase 2: Core Implementation
Implement the JSONL parsing and flattening logic in the file processor. This includes reading the file line-by-line, analyzing all records to discover the complete schema, flattening nested structures, and creating the SQLite table with proper column names and data types.

### Phase 3: Integration
Update the FastAPI endpoint to accept JSONL files, update the frontend UI to inform users about JSONL support, and create comprehensive test files and test cases to ensure the feature works correctly with various data structures and edge cases.

## Step by Step Tasks

### 1. Create Constants File
- Create `app/server/core/constants.py` with delimiter configuration
- Define `NESTED_FIELD_DELIMITER = "__"` for nested object flattening
- Define `LIST_INDEX_DELIMITER = "_"` for list item indexing
- Add docstrings explaining the purpose of each constant

### 2. Implement Field Flattening Utilities
- Add `flatten_json_object()` helper function in `file_processor.py`
- Implement recursive flattening for nested objects using `NESTED_FIELD_DELIMITER`
- Implement list handling by appending index with `LIST_INDEX_DELIMITER`
- Handle edge cases: empty objects, null values, deeply nested structures
- Add comprehensive docstrings with examples

### 3. Implement JSONL Schema Discovery
- Add `discover_jsonl_schema()` helper function in `file_processor.py`
- Read entire JSONL file line-by-line to collect all possible fields
- Track field types across records for type consistency
- Return complete schema with all discovered fields
- Handle malformed lines gracefully with error logging

### 4. Implement JSONL to SQLite Conversion
- Create `convert_jsonl_to_sqlite()` function in `file_processor.py`
- Follow existing patterns from `convert_csv_to_sqlite()` and `convert_json_to_sqlite()`
- Use `discover_jsonl_schema()` to get complete field list
- Flatten each record using `flatten_json_object()`
- Use pandas DataFrame for SQLite table creation
- Apply same security measures: table name sanitization, safe query execution
- Return same response structure: table_name, schema, row_count, sample_data

### 5. Update FastAPI Upload Endpoint
- Modify `/api/upload` endpoint in `server.py`
- Update file type validation to accept `.jsonl` files
- Add routing logic to call `convert_jsonl_to_sqlite()` for JSONL files
- Ensure error handling is consistent with existing file types
- Update endpoint docstring to mention JSONL support

### 6. Create Test JSONL Files
- Create `app/server/tests/assets/test_simple.jsonl` with flat structure
- Create `app/server/tests/assets/test_nested.jsonl` with nested objects and arrays
- Create `app/server/tests/assets/test_varying_schema.jsonl` with varying fields
- Create `app/server/tests/assets/test_large_list.jsonl` with lists of 5+ items
- Document the purpose of each test file in comments

### 7. Write Unit Tests for Flattening
- Add test class `TestJSONLFlattening` in `test_file_processor.py`
- Test `flatten_json_object()` with simple nested objects
- Test `flatten_json_object()` with arrays/lists
- Test `flatten_json_object()` with deeply nested structures (3+ levels)
- Test `flatten_json_object()` with mixed types (objects in arrays)
- Test edge cases: empty objects, null values, empty arrays

### 8. Write Unit Tests for Schema Discovery
- Add test class `TestJSONLSchemaDiscovery` in `test_file_processor.py`
- Test `discover_jsonl_schema()` with consistent schema
- Test `discover_jsonl_schema()` with varying schema across records
- Test `discover_jsonl_schema()` with nested structures
- Test `discover_jsonl_schema()` with malformed lines
- Test `discover_jsonl_schema()` with empty file

### 9. Write Integration Tests for JSONL Upload
- Add test methods to existing `TestFileProcessor` class
- Test `convert_jsonl_to_sqlite()` with simple flat JSONL
- Test `convert_jsonl_to_sqlite()` with nested objects and arrays
- Test `convert_jsonl_to_sqlite()` with varying schema
- Test table creation and schema verification
- Test sample data structure and content
- Test row count accuracy
- Verify flattened column names in schema

### 10. Update Frontend File Validation
- Modify `handleFileUpload()` function in `main.ts`
- Update file type checking to accept `.jsonl` extension
- Ensure drag-and-drop works with JSONL files
- Test file input element accepts JSONL files

### 11. Update Frontend UI Messaging
- Update `index.html` upload modal text to include JSONL
- Change "Upload .csv or .json files" to "Upload .csv, .json, or .jsonl files"
- Update drop zone text to mention JSONL support
- Ensure visual consistency with existing design

### 12. Add Edge Case Tests
- Test JSONL with only one line
- Test JSONL with empty lines (should be skipped)
- Test JSONL with inconsistent nesting depth
- Test JSONL with very large lists (10+ items)
- Test JSONL with special characters in keys
- Test JSONL with unicode characters in values

### 13. Run Complete Validation
- Execute all validation commands to ensure zero regressions
- Run backend test suite with pytest
- Manually test file upload with each test JSONL file
- Verify table creation and data accuracy in database
- Test natural language queries against JSONL-created tables
- Verify UI displays JSONL tables correctly
- Test table deletion with JSONL tables

## Testing Strategy

### Unit Tests
1. **Flattening Logic Tests**
   - Test `flatten_json_object()` with various nested structures
   - Verify delimiter usage and index notation
   - Test type preservation during flattening
   - Edge cases: nulls, empty objects, circular references prevention

2. **Schema Discovery Tests**
   - Test `discover_jsonl_schema()` with complete and partial schemas
   - Verify all fields are discovered across all records
   - Test type inference and consistency
   - Edge cases: empty files, single-record files, malformed lines

3. **Conversion Tests**
   - Test `convert_jsonl_to_sqlite()` with various JSONL structures
   - Verify table creation with correct schema
   - Test sample data accuracy
   - Verify row count matches input

### Integration Tests
1. **End-to-End Upload Tests**
   - Test complete upload flow for each test JSONL file
   - Verify API response structure and content
   - Test table persistence in SQLite database
   - Verify schema endpoint returns correct information

2. **Query Integration Tests**
   - Upload JSONL file and execute natural language queries
   - Verify flattened fields are queryable
   - Test joins between JSONL tables and other tables
   - Verify query results match expected data

3. **UI Integration Tests**
   - Test drag-and-drop with JSONL files
   - Test file input selection with JSONL files
   - Verify success messages and table display
   - Test table deletion with JSONL tables

### Edge Cases
1. **File Structure Edge Cases**
   - Empty JSONL file
   - Single-line JSONL file
   - JSONL with blank lines between records
   - JSONL with inconsistent field ordering
   - JSONL with very long field names

2. **Data Type Edge Cases**
   - Null values in various positions
   - Boolean values in nested structures
   - Numeric precision in nested objects
   - Date/time strings in various formats
   - Mixed types in arrays (should handle or error gracefully)

3. **Nesting Edge Cases**
   - Deeply nested objects (5+ levels)
   - Large arrays (100+ items)
   - Objects within arrays
   - Arrays within arrays
   - Combination of all above

4. **Security Edge Cases**
   - JSONL with malicious table names
   - JSONL with SQL injection attempts in field names
   - JSONL with extremely large field values
   - JSONL with special characters in keys

## Acceptance Criteria
1. ✅ Users can upload JSONL files through drag-and-drop or file selection
2. ✅ JSONL files are parsed line-by-line and all fields are discovered
3. ✅ Nested objects are flattened using `__` delimiter (e.g., `user__address__city`)
4. ✅ Array items are flattened using index notation (e.g., `tags_0`, `tags_1`)
5. ✅ Delimiter configuration is stored in `constants.py` for easy updates
6. ✅ Each JSONL file creates a single SQLite table
7. ✅ Upload endpoint returns correct schema, row count, and sample data
8. ✅ UI displays "Upload .csv, .json, or .jsonl files" messaging
9. ✅ At least 3 test JSONL files exist in `tests/assets/` directory
10. ✅ All existing tests pass without regression
11. ✅ New tests provide >90% coverage for JSONL functionality
12. ✅ Natural language queries work correctly against JSONL-created tables
13. ✅ Security measures (SQL injection protection) apply to JSONL processing
14. ✅ Error handling is robust for malformed JSONL files
15. ✅ Documentation in code includes examples of flattening behavior

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

### Backend Tests
- `cd app/server && uv run pytest` - Run all server tests including new JSONL tests
- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run file processor tests specifically with verbose output
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestJSONLFlattening -v` - Run flattening tests specifically
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestJSONLSchemaDiscovery -v` - Run schema discovery tests specifically
- `cd app/server && uv run pytest tests/test_sql_injection.py -v` - Verify security tests still pass

### Manual End-to-End Testing
- `./scripts/start.sh` - Start both backend and frontend servers
- Navigate to `http://localhost:5173` - Access the application
- Click "Upload Data" button - Verify modal mentions JSONL support
- Upload `app/server/tests/assets/test_simple.jsonl` - Verify success message and table creation
- Upload `app/server/tests/assets/test_nested.jsonl` - Verify flattened columns appear correctly
- Upload `app/server/tests/assets/test_varying_schema.jsonl` - Verify all fields discovered across records
- Execute query: "Show all records from test_simple" - Verify results display correctly
- Execute query: "Show user__name and user__address__city from test_nested" - Verify flattened fields are queryable
- Click × button on a JSONL table - Verify table deletion works
- Upload same JSONL file again - Verify table overwrite works

### Database Verification
- `cd app/server && sqlite3 db/database.db "SELECT name FROM sqlite_master WHERE type='table';"` - List all tables and verify JSONL tables exist
- `cd app/server && sqlite3 db/database.db "PRAGMA table_info(test_nested);"` - Verify flattened column names in schema
- `cd app/server && sqlite3 db/database.db "SELECT * FROM test_nested LIMIT 5;"` - Verify data was inserted correctly with flattened structure

## Notes

### Design Decisions
1. **Full Schema Discovery**: Reading the entire file to discover all fields ensures no data loss, even when fields appear in later records. This is critical for JSONL where schema can vary.

2. **Delimiter Choice**: Using `__` (double underscore) for nested objects is a common convention that's readable and unlikely to conflict with actual field names. Single underscore for list indices is concise and matches array notation.

3. **Index Notation for Lists**: Using `_0`, `_1`, etc. for list items allows querying specific positions and maintains order information. This is more useful than concatenating list values into a single field.

4. **Constants File**: Storing delimiters in a constants file makes it easy to adjust the flattening behavior globally if needed, and serves as a central location for other configuration values.

5. **Standard Library Only**: Using only Python's standard library (json module) for JSONL parsing ensures no new dependencies and maintains the project's lightweight nature.

### Future Considerations
1. **Configurable Flattening Depth**: Could add option to limit flattening depth to prevent extremely wide tables with deeply nested data.

2. **List Flattening Strategies**: Could offer alternative strategies like concatenating list values with a separator instead of creating separate columns.

3. **Type Hints and Validation**: Could add more sophisticated type detection to better map JSON types to SQLite types.

4. **Large File Streaming**: Current implementation loads entire file to discover schema. For extremely large files (>1GB), could implement two-pass approach or sampling strategy.

5. **Compression Support**: Could add support for `.jsonl.gz` compressed files for large datasets.

6. **Schema Caching**: Could cache discovered schemas for frequently uploaded file structures to speed up processing.

### Security Considerations
- All existing SQL injection protections apply to JSONL processing
- Table name sanitization handles special characters in filenames
- Field names are cleaned and validated before table creation
- No user input is directly concatenated into SQL queries
- Constants file is server-side only and not exposed to client

### Performance Notes
- Line-by-line reading ensures memory efficiency for large JSONL files
- Pandas DataFrame creation is efficient for batch insertion
- Schema discovery requires full file scan but is necessary for completeness
- Consider adding progress indicator for very large files in future iteration
