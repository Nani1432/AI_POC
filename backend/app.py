from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from .ai_service import generate_sql
from .query_validator import is_safe_query
from .db import execute_query, download_db_schema, get_database_info, get_db_schema, ensure_schema_file
import uvicorn
import json
from datetime import datetime
import os

app = FastAPI(title="AI to SQL API")

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    prompt: str

# Startup event to ensure schema file exists
@app.on_event("startup")
async def startup_event():
    """Ensure schema.sql file exists on app startup"""
    print("\n" + "="*60)
    print("INITIALIZING APPLICATION")
    print("="*60)
    ensure_schema_file()
    print("="*60 + "\n")

@app.get("/")
def read_root():
    return {"message": "AI to SQL PoC API is running"}

@app.post("/query")
async def process_query(request: QueryRequest):
    if not request.prompt:
        raise HTTPException(status_code=400, detail="Prompt is required")
    
    start_time = datetime.now()
    
    # 1. Generate SQL (now async)
    sql_query = await generate_sql(request.prompt)
    if not sql_query:
        generation_time = (datetime.now() - start_time).total_seconds()
        raise HTTPException(status_code=500, detail=f"Failed to generate SQL (Time: {generation_time:.2f}s)")
    
    # 2. Validate SQL
    print(f"DEBUG - Generated SQL: {sql_query}")
    if not is_safe_query(sql_query):
        generation_time = (datetime.now() - start_time).total_seconds()
        return {
            "error": "Security violation: Only SELECT queries are allowed.",
            "generated_sql": sql_query,
            "processing_time": generation_time
        }
    
    # 3. Execute SQL
    results, err = execute_query(sql_query)
    
    generation_time = (datetime.now() - start_time).total_seconds()
    
    if err:
        return {
            "error": f"Database error: {err}",
            "generated_sql": sql_query,
            "processing_time": generation_time
        }
    
    return {
        "generated_sql": sql_query,
        "results": results,
        "processing_time": generation_time
    }

@app.get("/schema/info")
async def schema_info():
    """Get database schema information."""
    info, err = get_database_info()
    if err:
        raise HTTPException(status_code=500, detail=f"Failed to fetch schema info: {err}")
    
    return {
        "status": "success",
        "database_info": info
    }

@app.get("/schema/description")
async def schema_description():
    """Get detailed schema description for the LLM."""
    schema = get_db_schema()
    if "Error" in schema:
        raise HTTPException(status_code=500, detail=schema)
    
    return {
        "status": "success",
        "schema": schema
    }

@app.get("/schema/download")
async def download_schema():
    """Download database schema as SQL file."""
    schema_sql, err = download_db_schema()
    if err:
        raise HTTPException(status_code=500, detail=f"Failed to download schema: {err}")
    
    if not schema_sql:
        raise HTTPException(status_code=404, detail="No schema found")
    
    # Create a temporary file with the schema
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"schema_export_{timestamp}.sql"
    filepath = os.path.join("/tmp", filename)
    
    # For Windows compatibility, use the temp directory
    if os.name == 'nt':  # Windows
        filepath = os.path.join(os.getenv('TEMP', '.'), filename)
    
    try:
        with open(filepath, 'w') as f:
            f.write(schema_sql)
        
        return FileResponse(
            path=filepath,
            filename=filename,
            media_type='text/sql'
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create schema file: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
