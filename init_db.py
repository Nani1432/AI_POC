import psycopg2
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def init_db():
    conn = None
    try:
        # Step 1: Connect to default 'postgres' database to ensure target database exists
        print(f"Connecting to database server at {os.getenv('DB_HOST', 'localhost')}...")
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres"),
            dbname="postgres",
            port=int(os.getenv("DB_PORT", "5432"))
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            # Check if database exists
            cur.execute("SELECT 1 FROM pg_database WHERE datname = 'ai_sql_poc'")
            exists = cur.fetchone()
            if not exists:
                cur.execute("CREATE DATABASE ai_sql_poc")
                print("Database 'ai_sql_poc' created.")
            else:
                print("Database 'ai_sql_poc' already exists.")
        conn.close()

        # Step 2: Connect to the target database 'ai_sql_poc'
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres"),
            dbname="ai_sql_poc",
            port=int(os.getenv("DB_PORT", "5432"))
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            print("Dropping existing tables for a clean slate...")
            # Drop tables in proper order due to foreign keys
            tables_to_drop = [
                "order_items", "orders", "reviews", "products", 
                "categories", "claims", "policies", "policy_types", 
                "documents", "payments", "agents", "customers", "users"
            ]
            for table in tables_to_drop:
                try:
                    cur.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
                except Exception as e:
                    print(f"  Warning dropping {table}: {e}")

            print("Applying new e-commerce schema from schema.sql...")
            schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
            with open(schema_path, "r") as f:
                sql = f.read()
                # Split statements by semicolon and execute each one
                statements = sql.split(';')
                for statement in statements:
                    statement = statement.strip()
                    if statement:  # Only execute non-empty statements
                        cur.execute(statement)
            
            print("✅ Database schema initialized successfully (E-commerce domain).")
            
    except Exception as e:
        print(f"❌ Error initializing database: {e}")
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    init_db()
