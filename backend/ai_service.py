import ollama
from functools import lru_cache
from .db import get_db_schema, get_table_columns_for_llm

# Simple in-memory cache for prompt results
# Key: prompt, Value: sql_query
_prompt_cache = {}

async def generate_sql(user_prompt: str, model: str = "llama3") -> str:
    """
    Sends the user prompt and database schema to Ollama and returns the generated SQL.
    Uses Llama3 model for stable and reliable performance.
    """
    # 1. Check Cache
    if user_prompt in _prompt_cache:
        print(f"🚀 Cache hit: {user_prompt}")
        return _prompt_cache[user_prompt]

    schema = get_db_schema()
    columns_list = get_table_columns_for_llm()
    
    system_prompt = f"""
You are an expert PostgreSQL SQL analyst. Your task is to convert natural language questions into valid PostgreSQL SELECT queries ONLY.

{schema}

================================================================================
EXACT COLUMN NAMES (DO NOT INVENT OR ASSUME DIFFERENT NAMES):
================================================================================
{columns_list}

================================================================================
CRITICAL RULES:
================================================================================

1. **COLUMN NAMES - USE EXACTLY AS LISTED:**
   - ONLY use columns that explicitly belong to the table in the list above.
   - DO NOT assume a column exists in a table just because it's relevant (e.g., category_name is in categories, NOT in products).
   - VERIFY: Every column selected or used in WHERE/JOIN must match its table in the list above.
   - If a column doesn't exist in the list, DO NOT USE IT.

2. **TABLE ALIASES & MAPPING:**
   - Use short, meaningful aliases (e.g., `p`, `cat`, `cust`).
   - Prefix EVERY column with its table alias: `p.product_name`, `cust.email`.
   - DOUBLE CHECK that the prefixed column actually exists in that table!
   
3. **JOIN CONDITIONS:**
   - Use only the relationships shown in "QUICK REFERENCE - TABLE RELATIONSHIPS" or inferred from schema (matching names like product_id)
   - Do NOT assume relationships that are not logically consistent
   - Always use the exact foreign key columns

4. **DATE OPERATIONS (PostgreSQL only):**
   - Use: CURRENT_DATE - INTERVAL 'X days/months/years'
   - Use: table.date_column for comparisons
   - Example: WHERE order_date > CURRENT_DATE - INTERVAL '3 months'
   - DO NOT use MySQL syntax (like DATE_SUB)

5. **VALIDATION BEFORE RETURNING:**
   ✓ Every column exists in its table (check the list above - DO NOT GUESS)
   ✓ All table aliases are consistent
   ✓ JOINs use correct foreign keys
   ✓ SELECT columns match table aliases correctly
   ✓ PostgreSQL syntax

If ANY column doesn't exist or you're unsure, return empty string.
Return ONLY the SQL query (no markdown, no explanations, no backticks).
"""
    
    try:
        # Use AsyncClient for non-blocking calls
        client = ollama.AsyncClient()
        response = await client.chat(model=model, messages=[
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt},
        ])
        
        sql_query = response['message']['content'].strip()
        
        # 1. Handle markdown code blocks
        if "```sql" in sql_query:
            sql_query = sql_query.split("```sql")[1].split("```")[0].strip()
        elif "```" in sql_query:
            sql_query = sql_query.split("```")[1].split("```")[0].strip()
            
        # 2. Extract from first SELECT to last semicolon if there's still text
        if "SELECT" in sql_query.upper():
            start_idx = sql_query.upper().find("SELECT")
            sql_query = sql_query[start_idx:]
            
            # If there's a semicolon, take everything before and including it
            if ";" in sql_query:
                sql_query = sql_query[:sql_query.find(";") + 1]
        
        sql_query = sql_query.strip()
        
        # Save to cache if result is valid
        if sql_query:
            _prompt_cache[user_prompt] = sql_query
            
        return sql_query
    except Exception as e:
        print(f"Error calling Ollama: {e}")
        return ""
