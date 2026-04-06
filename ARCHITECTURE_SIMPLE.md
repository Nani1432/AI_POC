# Architecture Flow

```
┌──────────────────────────────────────────────────────────────┐
│ 1. LOAD CREDENTIALS - .env File                              │
│    └─ DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT        │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 2. CONNECT TO DATABASE - PostgreSQL                          │
│    └─ Establish connection using credentials                 │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 3. DOWNLOAD SCHEMA - Query Database                          │
│    └─ Fetch table structures, save to schema.sql             │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 4. API READY - FastAPI Startup + Streamlit UI                │
│    └─ Backend on port 8000, Frontend ready                   │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 5. USER INPUT - Streamlit UI                                 │
│    └─ Natural language query from user                       │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 6. SEND QUERY - Streamlit → FastAPI Backend                  │
│    └─ POST /query endpoint                                   │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 7. GENERATE SQL - Ollama LLM (Llama3)                         │
│    └─ Fetch schema + columns, convert to SQL                 │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 8. VALIDATE SQL - Security Check                             │
│    └─ Only SELECT queries allowed (block INSERT/UPDATE/etc)  │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 9. EXECUTE QUERY - PostgreSQL                                │
│    └─ Run validated SQL on database                          │
└──────────────────┬───────────────────────────────────────────┘
                   │
┌──────────────────▼───────────────────────────────────────────┐
│ 10. DISPLAY RESULTS - Streamlit UI                           │
│     └─ Show generated SQL + Results table with pagination    │
└───────────────────────────────────────────────────────────────┘
```

**Stack:** Streamlit → FastAPI → Ollama + Validator → PostgreSQL
