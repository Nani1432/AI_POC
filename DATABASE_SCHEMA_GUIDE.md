# Database Schema Management Guide

## Overview

This guide explains how to use the new database schema management features that allow you to:
- Download/export database schema as SQL
- Get database information and metadata
- Execute queries against the database

---

## API Endpoints

### 1. **Download Database Schema**
**GET** `/schema/download`

Downloads the current database schema as a SQL file that can be backed up or transferred.

**Response:** 
- Returns a `.sql` file with all CREATE TABLE statements and indexes
- Filename format: `schema_export_YYYYMMDD_HHMMSS.sql`

**Example Usage:**
```bash
# Using curl
curl http://localhost:8000/schema/download -o my_schema.sql

# Using PowerShell
Invoke-WebRequest -Uri "http://localhost:8000/schema/download" -OutFile "schema.sql"
```

**Use Case:** 
- Backup database schema
- Share schema with team members
- Migrate schema to another database

---

### 2. **Get Database Information**
**GET** `/schema/info`

Returns metadata about the current database (table count, table names, column count).

**Response:**
```json
{
  "status": "success",
  "database_info": {
    "table_count": 5,
    "tables": ["users", "orders", "products", "customers", "logs"],
    "column_count": 28
  }
}
```

**Use Case:** Quick overview of database structure and statistics.

---

### 3. **Get Schema Description**
**GET** `/schema/description`

Returns a detailed schema description for the AI/LLM to understand table and column structure.

**Response:**
```json
{
  "status": "success",
  "schema": "Database Schema:\n\nTable: public.users\n  - id (integer)\n  - name (character varying)\n..."
}
```

**Use Case:** Provides context for natural language to SQL conversion.

---

### 4. **Execute Query**
**POST** `/query`

Execute a natural language query that gets converted to SQL and executed.

**Request Body:**
```json
{
  "prompt": "Show me all users who placed orders in the last 30 days"
}
```

**Response:**
```json
{
  "generated_sql": "SELECT u.* FROM users u JOIN orders o ON u.id = o.user_id WHERE o.created_at >= NOW() - INTERVAL '30 days';",
  "results": [...]
}
```

**Use Case:** Query database using natural language.

---

## Workflow Examples

### Example 1: Backup Database Schema

```bash
# Download current schema
curl http://localhost:8000/schema/download -o database_backup.sql

# View the downloaded file
cat database_backup.sql
```

### Example 2: Check Database Structure

```bash
# Get database information
curl http://localhost:8000/schema/info

# Get detailed schema description
curl http://localhost:8000/schema/description
```

### Example 3: Execute Natural Language Query

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "What are the top 10 most reviewed products?"
  }'
```

---

## PowerShell Examples

### Download Schema with PowerShell

```powershell
Invoke-WebRequest -Uri "http://localhost:8000/schema/download" `
    -OutFile "exported_schema.sql"

Write-Host "Schema exported to exported_schema.sql"
```

### Get Database Info

```powershell
$info = Invoke-RestMethod -Uri "http://localhost:8000/schema/info"
$info.database_info | ConvertTo-Json
```

---

## Python Examples

### Using requests library

```python
import requests
import json

BASE_URL = "http://localhost:8000"

# 1. Download schema
def download_schema():
    response = requests.get(f"{BASE_URL}/schema/download")
    with open("schema.sql", "wb") as f:
        f.write(response.content)
    print("Schema downloaded to schema.sql")

# 3. Get database info
def get_db_info():
    response = requests.get(f"{BASE_URL}/schema/info")
    return response.json()

# 4. Execute query
def execute_query(prompt):
    response = requests.post(
        f"{BASE_URL}/query",
        json={"prompt": prompt}
    )
    return response.json()

# Usage
if __name__ == "__main__":
    # Get database info
    info = get_db_info()
    print(f"Tables in database: {info['database_info']['tables']}")
    
    # Download schema
    download_schema()
    
    # Execute a query
    result = execute_query("Show me all active users")
    print(f"Generated SQL: {result['generated_sql']}")
    print(f"Results: {result['results']}")
```

---

## Database Connection Configuration

Update your `.env` file with database credentials:

```ini
DB_HOST=localhost
DB_USER=postgres
DB_PASSWORD=your_password
DB_NAME=ai_sql_poc
DB_PORT=5432
```

---

## Important Notes

1. **Schema Backup**: Always backup your schema before making major changes to the database structure.

2. **Data Safety**: Only SELECT queries are allowed through the query endpoint for security.

3. **PostgreSQL Compatibility**: These features are optimized for PostgreSQL. Some SQL syntax may differ for other database systems.

4. **File Handling**: Downloaded schema files are created in the system's temp directory and should be saved immediately.

5. **Indexes**: The schema export includes all indexes except primary key indexes (which are created automatically).

---

## Troubleshooting

### Connection Issues

```bash
# Test database connection
psql -h localhost -U postgres -d ai_sql_poc -c "SELECT 1"
```

### Schema Export Empty

Check that tables exist in the public schema:

```sql
SELECT tablename FROM pg_tables WHERE schemaname = 'public';
```

### Permission Denied

Ensure the PostgreSQL user has appropriate permissions:

```sql
GRANT ALL PRIVILEGES ON DATABASE ai_sql_poc TO postgres;
```

---

## Feature Summary

| Feature | Endpoint | Method | Purpose |
|---------|----------|--------|---------|

| Download Schema | `/schema/download` | GET | Export schema as SQL file |
| Database Info | `/schema/info` | GET | Get table and column statistics |
| Schema Description | `/schema/description` | GET | Get schema for AI/LLM context |
| Execute Query | `/query` | POST | Execute natural language queries |

---

## Next Steps

1. Start your backend: `python -m uvicorn backend.app:app --reload`
2. Use the endpoints to manage your database schema
3. Test natural language queries with the query endpoint

