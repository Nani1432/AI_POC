# AI-Powered E-commerce NL-to-SQL PoC

This Proof of Concept (PoC) application allows users to query an **e-commerce database** (customers, products, orders, reviews) using natural language. It leverages **Ollama (Llama 3)** to convert user prompts into SQL queries, which are then executed against a local PostgreSQL database.

## System Architecture

- **Frontend**: Streamlit (Python) - Provides a user-friendly chat-like interface.
- **Backend**: FastAPI (Python) - Handles API requests, coordinates with Ollama, and manages database connections.
- **AI Engine**: Ollama (Llama 3) - Local LLM for NL-to-SQL translation.
- **Database**: PostgreSQL - Stores the data being queried.

---

## Prerequisites

Before setting up the project, ensure you have the following installed:

1. **Python 3.9+**
2. **PostgreSQL** (Running locally on port 5432)
3. **Ollama** (Running locally)

---

## Setup Instructions

### 1. Clone & Environment Setup

Open PowerShell in the project root directory and run the initialization script:

```powershell
.\setup_env.ps1
```
*This script creates a virtual environment (`venv`) and installs all necessary dependencies.*

### 2. Configure Environment Variables

Create or update the `.env` file in the project root with your PostgreSQL credentials:

```ini
DB_HOST=localhost
DB_USER=postgres
DB_PASSWORD=your_password
DB_NAME=ai_sql_poc
DB_PORT=5432
```

### 3. Initialize the Database

Run the database initialization script to create the database and sample tables:

```powershell
.\venv\Scripts\Activate.ps1
python init_db.py
```
*This creates the `ai_sql_poc` database and a `users` table with dummy data.*

### 4. Pull the AI Model

Ensure Ollama is running, then pull the Llama 3 model:

```powershell
ollama pull llama3
```

---

## Running the Application

You can start both the backend and frontend simultaneously using the provided run script:

```powershell
.\run_app.ps1
```

Alternatively, you can start them manually in separate terminals:

**Backend (Terminal 1):**
```powershell
.\venv\Scripts\Activate.ps1
uvicorn backend.app:app --reload
```

**Frontend (Terminal 2):**
```powershell
.\venv\Scripts\Activate.ps1
streamlit run frontend/streamlit_app.py
```

---

## Project Structure

- `backend/`
  - `app.py`: FastAPI entry point.
  - `ai_service.py`: Logic for communicating with Ollama.
  - `db.py`: Database connection pool and execution logic.
  - `query_validator.py`: Basic security checks (SELECT only).
- `frontend/`
  - `streamlit_app.py`: Streamlit UI.
- `init_db.py`: Database setup script.
- `setup_db.sql`: SQL schema for the PoC.
- `.env`: Configuration file (excluded from Git).

---

## Sample E-commerce Queries to Try

- "Show me the top 5 most expensive products"
- "Who are the top 10 customers by total order amount?"
- "List all products in the 'Electronics' category"
- "What is the average rating for each product?"
- "Show all orders that were placed in the last 30 days"

---

## Security Note

This PoC includes a basic query validator that only allows `SELECT` statements to prevent accidental data modification or deletion.
