import os
import psycopg2
from psycopg2 import pool
from dotenv import load_dotenv
from datetime import datetime
from functools import lru_cache

# Load environment variables from .env file
load_dotenv()

# Database configuration from .env
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
DB_NAME = os.getenv("DB_NAME", "ai_sql_poc")
DB_PORT = int(os.getenv("DB_PORT", 5432))

# Schema file path - save to project root
SCHEMA_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL_FILE = os.path.join(SCHEMA_DIR, "schema.sql")

# Initialize connection pool (min=2, max=10 connections)
try:
    connection_pool = pool.ThreadedConnectionPool(
        minconn=2,
        maxconn=10,
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=DB_NAME,
        port=DB_PORT
    )
    print(f"✅ Connection pool initialized: {DB_NAME} at {DB_HOST}:{DB_PORT}")
except Exception as e:
    print(f"❌ Failed to initialize connection pool: {e}")
    connection_pool = None

def get_connection():
    """Get a database connection from the pool"""
    try:
        if connection_pool is None:
            raise Exception("Connection pool not initialized")
        conn = connection_pool.getconn()
        return conn
    except pool.PoolError as e:
        print(f"❌ Failed to get connection from pool: {e}")
        raise
    except Exception as e:
        print(f"❌ Connection pool error: {e}")
        raise

def return_connection(conn):
    """Return a connection back to the pool"""
    if connection_pool is not None and conn is not None:
        try:
            connection_pool.putconn(conn)
        except Exception as e:
            print(f"⚠️  Error returning connection to pool: {e}")

def download_schema():
    """Download the entire database schema and save it to a local SQL file"""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get all tables from public schema
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        
        if not tables:
            print("⚠️  No tables found in the database")
            cursor.close()
            return_connection(conn)
            return ""
        
        schema = "-- Database Schema Export\n"
        schema += f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        schema += f"-- Database: {DB_NAME}\n"
        schema += f"-- Host: {DB_HOST}:{DB_PORT}\n"
        schema += f"-- Tables: {len(tables)}\n\n"
        
        for (table,) in tables:
            # Get all columns for this table
            cursor.execute(f"""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = '{table}'
                ORDER BY ordinal_position
            """)
            columns = cursor.fetchall()
            
            if columns:
                col_defs = []
                for col_name, col_type, is_nullable, col_default in columns:
                    col_def = f"    {col_name} {col_type}"
                    
                    if col_default:
                        col_def += f" DEFAULT {col_default}"
                    
                    if is_nullable == "NO":
                        col_def += " NOT NULL"
                    
                    col_defs.append(col_def)
                
                schema += f"CREATE TABLE {table} (\n"
                schema += ",\n".join(col_defs)
                schema += "\n);\n\n"
        
        cursor.close()
        return_connection(conn)
        
        return schema
        
    except Exception as e:
        print(f"❌ Error downloading schema: {e}")
        raise

def save_schema_file():
    """Download schema and save it to the local project directory"""
    print(f"📥 Downloading schema from {DB_NAME}...")
    
    schema = download_schema()
    
    if not schema:
        print("❌ No schema data to save")
        return False
    
    try:
        with open(SQL_FILE, "w") as f:
            f.write(schema)
        
        file_size = os.path.getsize(SQL_FILE)
        print(f"✅ Schema saved successfully: {SQL_FILE}")
        print(f"   File size: {file_size} bytes")
        return True
        
    except IOError as e:
        print(f"❌ Error saving schema file: {e}")
        return False

def ensure_schema_file():
    """Ensure schema file exists, download if needed"""
    if os.path.exists(SQL_FILE):
        file_size = os.path.getsize(SQL_FILE)
        print(f"✓ Schema file already exists: {SQL_FILE} ({file_size} bytes)")
        return True
    
    print("Schema not found → fetching from database...")
    return save_schema_file()

def execute_schema():
    """Execute the schema file against the database"""
    if not os.path.exists(SQL_FILE):
        print(f"❌ Schema file not found: {SQL_FILE}")
        return False
    
    try:
        with open(SQL_FILE, "r") as f:
            schema_sql = f.read()
        
        conn = get_connection()
        cursor = conn.cursor()
        
        # Execute the schema
        cursor.execute(schema_sql)
        conn.commit()
        
        cursor.close()
        return_connection(conn)
        
        print("✅ Schema executed successfully")
        return True
        
        print("✅ Schema executed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error executing schema: {e}")
        return False

def execute_query(sql_query):
    """
    Execute a SELECT query against the database
    Returns: (results, error)
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute(sql_query)
        
        # Fetch column names
        column_names = [desc[0] for desc in cursor.description] if cursor.description else []
        
        # Fetch all results
        rows = cursor.fetchall()
        
        # Convert to list of dictionaries
        results = [dict(zip(column_names, row)) for row in rows]
        
        cursor.close()
        return_connection(conn)
        
        return results, None
        
    except Exception as e:
        return None, str(e)

def execute_schema_ddl(schema_sql):
    """
    Execute DDL statements to create tables
    Returns: (success, message)
    """
    if not schema_sql or not schema_sql.strip():
        return False, "Schema SQL is empty"
    
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Split multiple statements and execute
        statements = [s.strip() for s in schema_sql.split(';') if s.strip()]
        
        for statement in statements:
            cursor.execute(statement)
        
        conn.commit()
        cursor.close()
        return_connection(conn)
        
        message = f"Successfully executed {len(statements)} SQL statement(s)"
        return True, message
        
    except Exception as e:
        return False, str(e)

def download_db_schema():
    """
    Download the database schema as SQL text
    Returns: (schema_sql, error)
    """
    try:
        schema = download_schema()
        return schema, None
    except Exception as e:
        return None, str(e)

def get_database_info():
    """
    Get database information (table count, table names, column count)
    Returns: (info_dict, error)
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get table list
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = [row[0] for row in cursor.fetchall()]
        
        # Get column count
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.columns 
            WHERE table_schema = 'public'
        """)
        column_count = cursor.fetchone()[0]
        
        cursor.close()
        return_connection(conn)
        
        info = {
            "table_count": len(tables),
            "tables": tables,
            "column_count": column_count
        }
        
        return info, None
        
    except Exception as e:
        return None, str(e)

@lru_cache(maxsize=1)
def get_db_schema():
    """
    Get database schema as formatted text for LLM context with relationships
    Returns: schema description as string
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        # Get all tables from public schema
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        
        schema_text = "DATABASE SCHEMA:\n"
        schema_text += "="*70 + "\n\n"
        
        for (table,) in tables:
            schema_text += f"📊 TABLE: {table}\n"
            schema_text += "-"*70 + "\n"
            
            # Get columns for this table
            cursor.execute(f"""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = '{table}'
                ORDER BY ordinal_position
            """)
            columns = cursor.fetchall()
            
            # Determine column details
            schema_text += "Columns:\n"
            for col_name, col_type, is_nullable, col_default in columns:
                nullable_str = "nullable" if is_nullable == "YES" else "NOT NULL"
                default_str = f", DEFAULT {col_default}" if col_default else ""
                schema_text += f"  • {col_name}: {col_type} ({nullable_str}){default_str}\n"
            
            # Get foreign keys for this table
            cursor.execute(f"""
                SELECT 
                    kcu.column_name,
                    ccu.table_name AS foreign_table_name,
                    ccu.column_name AS foreign_column_name
                FROM information_schema.table_constraints AS tc
                JOIN information_schema.key_column_usage AS kcu
                    ON tc.constraint_name = kcu.constraint_name
                    AND tc.table_schema = kcu.table_schema
                JOIN information_schema.constraint_column_usage AS ccu
                    ON ccu.constraint_name = tc.constraint_name
                    AND ccu.table_schema = tc.table_schema
                WHERE tc.constraint_type = 'FOREIGN KEY'
                    AND tc.table_name = '{table}'
                ORDER BY kcu.column_name
            """)
            foreign_keys = cursor.fetchall()
            
            if foreign_keys:
                schema_text += "\nForeign Keys (Relationships):\n"
                for fk_col, fk_table, fk_table_col in foreign_keys:
                    schema_text += f"  🔗 {fk_col} → {fk_table}.{fk_table_col}\n"
            
            schema_text += "\n"
        
        # Add table relationships summary
        schema_text += "\nQUICK REFERENCE - TABLE RELATIONSHIPS:\n"
        schema_text += "="*70 + "\n"
        
        cursor.execute("""
            SELECT 
                tc.table_name,
                kcu.column_name,
                ccu.table_name AS foreign_table,
                ccu.column_name AS foreign_column
            FROM information_schema.table_constraints AS tc
            JOIN information_schema.key_column_usage AS kcu
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage AS ccu
                ON ccu.constraint_name = tc.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY'
            ORDER BY tc.table_name, kcu.column_name
        """)
        relationships = cursor.fetchall()
        
        if relationships:
            for table_name, col, fk_table, fk_col in relationships:
                schema_text += f"• {table_name}.{col} joins to {fk_table}.{fk_col}\n"
        else:
            schema_text += "• No foreign key relationships defined\n"
        
        cursor.close()
        return_connection(conn)
        
        return schema_text
        
    except Exception as e:
        return f"Error retrieving schema: {str(e)}"

@lru_cache(maxsize=1)
def get_table_columns_for_llm():
    """
    Get all table columns in a simple format for LLM instruction
    Returns: formatted string like "table_name: col1, col2, col3"
    """
    try:
        conn = get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = cursor.fetchall()
        
        columns_text = ""
        
        for (table,) in tables:
            cursor.execute(f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public' AND table_name = '{table}'
                ORDER BY ordinal_position
            """)
            columns = [row[0] for row in cursor.fetchall()]
            columns_text += f"{table}: {', '.join(columns)}\n"
        
        cursor.close()
        return_connection(conn)
        
        return columns_text
        
    except Exception as e:
        return f"Error retrieving columns: {str(e)}"

def clear_db_cache():
    """Clear the schema and columns cache"""
    get_db_schema.cache_clear()
    get_table_columns_for_llm.cache_clear()
    print("🧹 Database schema cache cleared")

# Run on import
if __name__ == "__main__":
    print("\n" + "="*60)
    print("DATABASE SCHEMA MANAGEMENT")
    print("="*60)
    print(f"Configuration:")
    print(f"  Host: {DB_HOST}")
    print(f"  Port: {DB_PORT}")
    print(f"  Database: {DB_NAME}")
    print(f"  User: {DB_USER}")
    print(f"  Schema File: {SQL_FILE}")
    print("="*60 + "\n")
    
    ensure_schema_file()