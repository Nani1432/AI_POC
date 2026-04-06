# Technical Documentation - AI POC Project

**Project:** AI Natural Language to SQL Query System  
**Version:** 1.0  
**Date:** April 1, 2026

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture](#architecture)
3. [Database Management](#database-management)
4. [Backend Implementation](#backend-implementation)
5. [Frontend Implementation](#frontend-implementation)
6. [Configuration](#configuration)
7. [API Endpoints](#api-endpoints)
8. [Key Functions](#key-functions)
9. [Error Handling & Improvements](#error-handling--improvements)
10. [Workflow](#workflow)

---

## Project Overview

### Purpose
Convert natural language user queries into SQL statements and execute them against a PostgreSQL database using AI/LLM (Ollama).

### Tech Stack
- **Backend:** FastAPI, Python 3.x
- **Frontend:** Streamlit
- **Database:** PostgreSQL
- **AI/LLM:** Ollama (Llama3 model)
- **Server:** Uvicorn

### Database
- **Host:** localhost:5432
- **Database Name:** ai_sql_poc
- **User:** postgres
- **Credentials Source:** `.env` file

### Database Tables (8 total)
1. `agents` - Insurance agents
2. `claims` - Insurance claims
3. `customers` - Customer information
4. `documents` - Policy documents
5. `payments` - Payment records
6. `policies` - Insurance policies
7. `policy_types` - Policy type definitions
8. `users` - System users

---

## Architecture

### System Flow Diagram
```
User Input (Streamlit UI)
         ↓
Natural Language Query
         ↓
FastAPI Backend (/query endpoint)
         ↓
AI Service (Ollama - Llama3)
         ↓
Generates PostgreSQL SQL
         ↓
Query Validator (Security Check)
         ↓
Database Execution
         ↓
Results → Streamlit UI Display
```

### Component Structure
```
AI_POC/
├── backend/
│   ├── app.py              # FastAPI application
│   ├── db.py               # Database operations
│   ├── ai_service.py       # LLM integration
│   ├── query_validator.py  # SQL security validation
├── frontend/
│   └── streamlit_app.py    # Web UI
├── schema.sql              # Exported database schema
├── .env                    # Configuration
├── requirements.txt        # Dependencies
└── DATABASE_SCHEMA_GUIDE.md
```

---

## Database Management

### Schema Download Process

#### Automatic (On App Startup)
```python
# File: backend/app.py
@app.on_event("startup")
async def startup_event():
    ensure_schema_file()
```
- Runs automatically when FastAPI app starts
- Checks if `schema.sql` exists
- Downloads from database if missing
- Saves to project root

#### Manual (If Needed)
```bash
python backend/db.py
```

### Key Database Functions

#### 1. `get_connection()`
- **Purpose:** Create database connection using .env credentials
- **Returns:** psycopg2 connection object
- **Error Handling:** Raises OperationalError if connection fails

#### 2. `download_schema()`
- **Purpose:** Download all tables and their columns from database
- **Returns:** Schema as formatted SQL string
- **Details:**
  - Queries information_schema for table definitions
  - Extracts column names, data types, defaults
  - Includes NOT NULL constraints
  - Generates CREATE TABLE statements

#### 3. `save_schema_file()`
- **Purpose:** Download schema and save to `schema.sql`
- **Returns:** Boolean (success/failure)
- **File Location:** Project root

#### 4. `ensure_schema_file()`
- **Purpose:** Ensure schema file exists before app runs
- **Logic:**
  - Check if `schema.sql` exists
  - If yes: log success message
  - If no: download and save

#### 5. `execute_query(sql_query)`
- **Purpose:** Execute SELECT queries against database
- **Parameters:** sql_query (string)
- **Returns:** (results list, error message)
- **Details:**
  - Fetches column names from cursor.description
  - Converts rows to list of dictionaries
  - Safe error handling

#### 6. `get_database_info()`
- **Purpose:** Get database statistics
- **Returns:** 
  ```json
  {
    "table_count": 8,
    "tables": ["agents", "claims", ...],
    "column_count": 73
  }
  ```

#### 7. `get_db_schema()`
- **Purpose:** Generate detailed schema description for LLM
- **Returns:** Formatted schema text with:
  - Table names and columns
  - Data types and constraints
  - Foreign key relationships
  - Quick reference join paths

#### 8. `get_table_columns_for_llm()` [NEW - DYNAMIC]
- **Purpose:** Fetch exact column names for AI instruction
- **Returns:**
  ```
  agents: agent_id, name, email, phone, region, commission_rate, hire_date
  claims: claim_id, policy_id, claim_date, ...
  customers: customer_id, first_name, last_name, ...
  ```
- **Dynamic:** Updates automatically if schema changes
- **Usage:** Injected into AI system prompt

---

## Backend Implementation

### Architecture: backend/app.py

#### Framework & Middleware
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AI to SQL API")

# CORS enabled for all origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

#### Startup Event
```python
@app.on_event("startup")
async def startup_event():
    """Ensure schema.sql file exists and download if needed"""
    print("INITIALIZING APPLICATION")
    ensure_schema_file()
```

### API Endpoints

#### 1. GET `/`
- **Purpose:** Health check
- **Response:** `{"message": "AI to SQL PoC API is running"}`

#### 2. POST `/query`
- **Purpose:** Convert natural language to SQL and execute
- **Request Payload:**
  ```json
  {
    "prompt": "Show me all customers who placed orders in the last 30 days"
  }
  ```
- **Response:**
  ```json
  {
    "generated_sql": "SELECT * FROM customers...",
    "results": [...]
  }
  ```
- **Error Response:**
  ```json
  {
    "error": "Database error: ...",
    "generated_sql": "SELECT * FROM customers..."
  }
  ```
- **Process Flow:**
  1. Validate prompt (required)
  2. Call `generate_sql()` for AI generation
  3. Validate SQL with `is_safe_query()`
  4. Execute with `execute_query()`
  5. Return results or error

#### 3. GET `/schema/info`
- **Purpose:** Get database metadata
- **Response:**
  ```json
  {
    "status": "success",
    "database_info": {
      "table_count": 8,
      "tables": ["agents", "claims", "customers", ...],
      "column_count": 73
    }
  }
  ```

#### 4. GET `/schema/description`
- **Purpose:** Get detailed schema for LLM context
- **Response:**
  ```json
  {
    "status": "success",
    "schema": "DATABASE SCHEMA:\n..."
  }
  ```

#### 5. GET `/schema/download`
- **Purpose:** Download schema as SQL file
- **Response:** File download (schema_export_YYYYMMDD_HHMMSS.sql)
- **Details:**
  - Creates temporary file
  - Windows-compatible temp directory
  - Returns as downloadable attachment

---

### AI Service: backend/ai_service.py

#### Function: `generate_sql(user_prompt, model="llama3")`

**Purpose:** Convert natural language to SQL using Ollama LLM

**Input:**
- `user_prompt` (string): Natural language query
- `model` (string): LLM model name (default: "llama3")

**Process:**
1. Fetch current database schema via `get_db_schema()`
2. Fetch current column list via `get_table_columns_for_llm()` [DYNAMIC]
3. Build system prompt with:
   - Schema description
   - Exact column names (from database)
   - PostgreSQL-specific rules
   - Examples of correct queries
4. Call Ollama chat API
5. Clean up response (remove markdown)
6. Return SQL query

**System Prompt Structure:**
```
You are an expert PostgreSQL SQL analyst...

[DATABASE SCHEMA - DYNAMIC]

EXACT COLUMN NAMES (DYNAMIC FROM DATABASE):
agents: agent_id, name, email, phone, ...
claims: claim_id, policy_id, claim_date, ...
customers: customer_id, first_name, last_name, ...

CRITICAL RULES:
1. Column Names - Use exactly as listed
2. Table Aliases - Use meaningful names
3. Join Conditions - Only use shown relationships
4. Date Operations - PostgreSQL syntax only
5. Validation - Check columns exist
```

**Key Instructions to LLM:**
- Use PostgreSQL syntax ONLY
- Use `CURRENT_DATE - INTERVAL '30 days'` for dates
- NO MySQL syntax (DATE_SUB, DATE_ADD)
- Use ILIKE for case-insensitive search
- Only SELECT queries allowed
- Return empty string if unsure

**Error Handling:**
- Catches Ollama connection errors
- Returns empty string on failure
- Logs error messages

---

### Query Validator: backend/query_validator.py

#### Function: `is_safe_query(sql_query)`

**Purpose:** Validate SQL query for security (SELECT-only)

**Validation Rules:**
1. Check for forbidden keywords:
   - INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE
   - EXEC, EXECUTE, PRAGMA
2. Allow only: SELECT, FROM, WHERE, JOIN, GROUP BY, ORDER BY, LIMIT, OFFSET
3. Check for common SQL injection patterns

**Response:**
- `True`: Safe to execute
- `False`: Blocked (security violation)

---

## Frontend Implementation

### Technology: Streamlit

**File:** `frontend/streamlit_app.py`

### Key Features

#### 1. Page Configuration
```python
st.set_page_config(
    page_title="AI Natural Language to SQL Query",
    page_icon="🤖",
    layout="wide"
)
```

#### 2. Session State Variables
- `current_page`: Pagination state
- `total_records`: Total results count
- `results_data`: Query results stored in session

#### 3. Main Sections

**Section 1: Title & Description**
```
🤖 AI Natural Language to SQL Query System
Convert natural language questions into SQL and fetch data
Built with FastAPI, Streamlit, and Ollama
```

**Section 2: Query Input**
- Text area for natural language prompt
- "Execute Query" button
- Spinner while processing

**Section 3: Results Display**
- Shows generated SQL in code block
- Pagination controls (Previous/Next)
- Results table with DataFrame

**Section 4: Error Handling**
- Shows security violations
- Shows database errors
- Displays generated SQL even on error

#### 4. Pagination Logic
- Records per page: 10 (configurable)
- Calculates total pages
- Previous/Next buttons
- Page indicator

---

## Configuration

### .env File
```ini
DB_HOST=localhost
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=ai_sql_poc
DB_PORT=5432
```

### Application Settings

**Backend (app.py):**
```python
api_url = "http://localhost:8000/query"
RECORDS_PER_PAGE = 10
```

**Frontend (streamlit_app.py):**
```python
api_url = "http://localhost:8001/query"
RECORDS_PER_PAGE = 10
```

---

## API Endpoints

### Endpoint Summary Table

| Endpoint | Method | Purpose | Returns |
|----------|--------|---------|---------|
| `/` | GET | Health check | Status message |
| `/query` | POST | Generate and execute SQL | Results or error |
| `/schema/info` | GET | Database metadata | Table count, names, columns |
| `/schema/description` | GET | Detailed schema | Full schema with relationships |
| `/schema/download` | GET | Download schema file | SQL file download |

### Example Usage

#### Query Execution
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me all active policies"
  }'
```

#### Get Database Info
```bash
curl http://localhost:8000/schema/info
```

#### Download Schema
```bash
curl http://localhost:8000/schema/download -o my_schema.sql
```

---

## Key Functions

### Database Functions (db.py)

| Function | Purpose | Input | Output |
|----------|---------|-------|--------|
| `get_connection()` | Create DB connection | None | psycopg2 connection |
| `download_schema()` | Download all tables | None | Schema SQL string |
| `save_schema_file()` | Save schema to file | None | Boolean |
| `ensure_schema_file()` | Check/create schema | None | Boolean |
| `execute_query()` | Execute SELECT | sql_query | (results, error) |
| `execute_schema_ddl()` | Execute DDL | schema_sql | (success, message) |
| `download_db_schema()` | Get schema for API | None | (schema, error) |
| `get_database_info()` | Get DB stats | None | (info_dict, error) |
| `get_db_schema()` | Schema for LLM | None | schema_text |
| `get_table_columns_for_llm()` | Get columns list | None | columns_text |

### API Functions (app.py)

| Endpoint | Function | Purpose |
|----------|----------|---------|
| POST `/query` | `process_query()` | Main query handler |
| GET `/schema/info` | `schema_info()` | Database info |
| GET `/schema/description` | `schema_description()` | Schema details |
| GET `/schema/download` | `download_schema()` | Download schema file |

### AI Functions (ai_service.py)

| Function | Purpose | Input | Output |
|----------|---------|-------|--------|
| `generate_sql()` | Convert NL to SQL | user_prompt | SQL query string |

---

## Error Handling & Improvements

### Issues Fixed

#### Issue 1: Database Name Typo
- **Problem:** `al_sql_poc` instead of `ai_sql_poc`
- **Solution:** Fixed in db.py connection string
- **Impact:** Connection now works correctly

#### Issue 2: Schema Not Auto-Generating
- **Problem:** Schema file only created when manually running db.py
- **Solution:** Added startup event to app.py
- **Impact:** Schema auto-generates when app starts

#### Issue 3: MySQL vs PostgreSQL Syntax
- **Problem:** AI generating `DATE_SUB()` instead of PostgreSQL interval syntax
- **Solution:** Enhanced system prompt with specific PostgreSQL rules
- **Impact:** Now generates correct `CURRENT_DATE - INTERVAL '30 days'`

#### Issue 4: Wrong Column Names
- **Problem:** AI using `cust.name` for customers (doesn't exist)
- **Solution:** Hardcoded columns → Now dynamic from database via `get_table_columns_for_llm()`
- **Impact:** Always uses correct column names

#### Issue 5: Table Alias Confusion
- **Problem:** AI mixing columns from different tables (using alias c.claim_id where c=customers)
- **Solution:** Enhanced prompt with explicit alias mapping and examples
- **Impact:** AI now correctly maps columns to aliased tables

#### Issue 6: Schema Upload/Apply Removed
- **Problem:** Users could upload incorrect schemas
- **Solution:** Removed `/schema` POST endpoint and upload UI from Streamlit
- **Impact:** Schema is read-only, managed automatically from database

### Dynamic Features

#### 1. Column Names (DYNAMIC)
- **Previous:** Hardcoded in system prompt
- **Current:** Fetched from database each query
- **Function:** `get_table_columns_for_llm()`
- **Benefit:** Auto-updates if schema changes

#### 2. Schema Description (DYNAMIC)
- **Purpose:** Provide LLM with current schema
- **Function:** `get_db_schema()`
- **Updates:** On each query execution
- **Includes:** Tables, columns, relationships

---

## Workflow

### Complete Query Execution Flow

```
1. USER SUBMITS QUERY (Streamlit UI)
   ↓
2. API REQUEST RECEIVED (/query endpoint)
   ├─ Validate prompt not empty
   ├─ Log request
   ↓
3. GENERATE SQL (AI Service)
   ├─ Fetch schema from DB (get_db_schema)
   ├─ Fetch column list from DB (get_table_columns_for_llm) [DYNAMIC]
   ├─ Build system prompt
   ├─ Call Ollama LLM
   ├─ Clean up response
   ↓
4. VALIDATE SQL (Query Validator)
   ├─ Check for SELECT-only
   ├─ Block harmful keywords (INSERT, DROP, etc.)
   ├─ Check for SQL injection patterns
   ↓
5. EXECUTE QUERY (Database)
   ├─ Connect to PostgreSQL
   ├─ Run SELECT query
   ├─ Fetch results as list of dicts
   ↓
6. RETURN RESULTS (API Response)
   ├─ Generated SQL
   ├─ Query results (rows)
   ├─ Error messages (if any)
   ↓
7. DISPLAY IN UI (Streamlit)
   ├─ Show generated SQL
   ├─ Show results in table
   ├─ Pagination controls
   ├─ Error messages (if any)
```

### Data Structure: Query Result
```python
{
  "generated_sql": "SELECT cust.customer_id, cust.first_name...",
  "results": [
    {"customer_id": 1, "first_name": "John", "last_name": "Doe", ...},
    {"customer_id": 2, "first_name": "Jane", "last_name": "Smith", ...},
    ...
  ]
}
```

### On Error
```python
{
  "error": "Database error: column xyz does not exist",
  "generated_sql": "SELECT * FROM..."
}
```

---

## Starting the Application

### Backend
```bash
cd /path/to/AI_POC
python -m uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd /path/to/AI_POC
streamlit run frontend/streamlit_app.py
```

### What Happens
1. Backend starts
2. Startup event triggers
3. `ensure_schema_file()` runs
4. Checks if `schema.sql` exists
5. If not, downloads from database
6. API ready to serve requests
7. Frontend connects to API

---

## Dependencies

### requirements.txt
```
fastapi
uvicorn
streamlit
psycopg2-binary
ollama
pydantic
python-dotenv
faker
```

### Key Package Versions
- FastAPI: Latest
- Streamlit: Latest
- psycopg2-binary: For PostgreSQL connection
- python-dotenv: For .env file loading
- ollama: For LLM integration

---

## Security Considerations

### 1. SQL Injection Prevention
- Query validator checks for harmful keywords
- Only SELECT queries allowed
- Parameterized queries for safe execution

### 2. Column Validation
- Columns fetched dynamically from database
- LLM instructed to use exact column names
- System prompt includes full column list

### 3. Database Credentials
- Stored in `.env` file
- Not hardcoded
- Not committed to git (add to .gitignore)

### 4. CORS Configuration
- Currently allows all origins (suitable for dev/POC)
- Should be restricted in production

---

## Performance Considerations

### Optimizations
1. **Dynamic Column Fetching:** Fetched per query (accurate but uses network)
2. **Pagination:** 10 records per page (optimize Streamlit UI rendering)
3. **Connection Pooling:** Could be implemented for multiple requests
4. **Caching:** Schema could be cached with TTL in production

---

## Future Enhancements

### Potential Improvements
1. **Connection Pooling:** Reuse database connections
2. **Query Caching:** Cache recent queries for fast re-execution
3. **Schema Caching:** Cache schema with TTL (5-10 minutes)
4. **Advanced Filtering:** Add data type validation for WHERE clauses
5. **Query Analytics:** Log and analyze query patterns
6. **Multi-Model Support:** Support multiple LLM models
7. **Authentication:** Add user authentication and authorization
8. **Rate Limiting:** Implement rate limiting for API
9. **Tests:** Add unit and integration tests
10. **Documentation:** Auto-generate API documentation (Swagger)

---

## Troubleshooting

### Issue: "Database connection failed"
- **Cause:** PostgreSQL not running or wrong credentials
- **Solution:** Check `.env` file, verify PostgreSQL is running

### Issue: "Schema file not found"
- **Cause:** First run, schema not yet downloaded
- **Solution:** Happens automatically on app startup

### Issue: "Unknown column" errors
- **Cause:** Schema mismatch or typo in query
- **Solution:** Check DATABASE_SCHEMA_GUIDE.md for exact column names

### Issue: "Ollama not responding"
- **Cause:** Ollama server not running
- **Solution:** Start Ollama servers in separate terminal

---

## File Structure Summary

```
AI_POC/
│
├── backend/
│   ├── __init__.py
│   ├── app.py                 # FastAPI application (8 endpoints)
│   ├── db.py                  # Database operations (10 functions)
│   ├── ai_service.py          # LLM integration (1 function)
│   ├── query_validator.py     # SQL security validation
│
├── frontend/
│   └── streamlit_app.py       # Web UI (single page)
│
├── schema.sql                 # Auto-generated schema export
├── .env                       # Configuration file
├── requirements.txt           # Dependencies
├── DATABASE_SCHEMA_GUIDE.md  # User guide
├── TECHNICAL_DOCUMENTATION.md (THIS FILE)
├── run_app.ps1               # PowerShell startup script
├── README.md                 # Project overview
```

---

## Summary

This AI POC system seamlessly integrates:
- **PostgreSQL Database** for persistent data storage
- **FastAPI Backend** for REST API and business logic
- **Ollama LLM** for natural language processing
- **Streamlit Frontend** for user-friendly interface

The system automatically:
- Downloads and maintains database schema
- Generates SQL from natural language
- Validates for security
- Executes queries
- Returns formatted results

All components are integrated with proper error handling, dynamic data fetching, and a clean workflow from user input to displayed results.

---

**End of Technical Documentation**
