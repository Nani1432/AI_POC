import streamlit as st
import requests
import pandas as pd

# Configure Streamlit page
st.set_page_config(
    page_title="AI Natural Language to SQL Query",
    page_icon="🤖",
    layout="wide"
)

# Title and Description
st.title("🤖 AI Natural Language to SQL Query System")
st.markdown("""
Convert your natural language questions into SQL queries and fetch data directly from the database.
Built with **FastAPI**, **Streamlit**, and **Ollama**.
""")

# Configuration
api_url = "http://localhost:8000/query"
RECORDS_PER_PAGE = 10

# Initialize session state for pagination
if "current_page" not in st.session_state:
    st.session_state.current_page = 0
if "total_records" not in st.session_state:
    st.session_state.total_records = 0
if "results_data" not in st.session_state:
    st.session_state.results_data = []

# Main Input Section
st.subheader("Query the Database")
user_prompt = st.text_area("Enter your prompt (e.g., 'Show me the top 5 selling products in Electronics')", height=100)

if st.button("Execute Query"):
    if user_prompt:
        # Clear old results
        st.session_state.results_data = []
        st.session_state.total_records = 0
        st.session_state.current_page = 0
        
        with st.spinner("AI is generating and executing SQL..."):
            try:
                import time
                start_ui_time = time.time()
                response = requests.post(api_url, json={"prompt": user_prompt})
                
                if response.status_code == 200:
                    data = response.json()
                    proc_time = data.get("processing_time", time.time() - start_ui_time)
                    
                    # 1. Show Generated SQL and Metrics
                    col_sql, col_metric = st.columns([3, 1])
                    with col_sql:
                        if "generated_sql" in data:
                            st.info("### Generated SQL Query")
                            st.code(data["generated_sql"], language="sql")
                    
                    with col_metric:
                        st.metric("Processing Time", f"{proc_time:.2f}s")
                        if proc_time < 0.5:
                            st.success("⚡ Cache Hit!")
                    
                    # 2. Check for Errors/Violations
                    if "error" in data:
                        st.error(f"Error: {data['error']}")
                    else:
                        # 3. Store results and reset pagination
                        results = data.get("results", [])
                        if results:
                            st.session_state.results_data = results
                            st.session_state.total_records = len(results)
                            st.session_state.current_page = 0
                            st.success(f"Found {len(results)} records")
                        else:
                            st.warning("No results found for this query.")
                else:
                    st.error(f"Backend API error: {response.status_code} - {response.text}")
            except Exception as e:
                st.error(f"Failed to connect to backend: {e}")
    else:
        st.warning("Please enter a prompt first.")

# Display results and pagination (outside Execute Query button logic)
if st.session_state.results_data:
    st.divider()
    st.subheader("Results")
    
    # Calculate pagination
    total_pages = (st.session_state.total_records + RECORDS_PER_PAGE - 1) // RECORDS_PER_PAGE
    start_idx = st.session_state.current_page * RECORDS_PER_PAGE
    end_idx = start_idx + RECORDS_PER_PAGE
    
    # Display pagination controls
    col1, col2, col3 = st.columns([1, 2, 1])
    with col1:
        if st.button("⬅️ Previous", disabled=(st.session_state.current_page == 0)):
            st.session_state.current_page -= 1
            st.rerun()
    
    with col2:
        st.write(f"**Page {st.session_state.current_page + 1} of {total_pages}** | Records {start_idx + 1}-{min(end_idx, st.session_state.total_records)}")
    
    with col3:
        if st.button("Next ➡️", disabled=(st.session_state.current_page >= total_pages - 1)):
            st.session_state.current_page += 1
            st.rerun()
    
    # Display current page results
    st.divider()
    page_results = st.session_state.results_data[start_idx:end_idx]
    df = pd.DataFrame(page_results)
    st.table(df)
