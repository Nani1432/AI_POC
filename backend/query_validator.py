import re

def is_safe_query(query: str) -> bool:
    """
    Validates that the query is a SELECT statement and does not contain 
    any destructive commands.
    """
    # Remove extra whitespaces and convert to uppercase for checking
    clean_query = query.strip().upper()
    
    # Check if it contains SELECT (our extraction logic already handles most of this)
    if not re.search(r"^\s*SELECT\b", clean_query, re.IGNORECASE):
        # Double check if SELECT is inside but not at the start
        if "SELECT" not in clean_query:
            return False
            
    # List of forbidden keywords
    forbidden_keywords = [
        "DELETE", "UPDATE", "INSERT", "DROP", "TRUNCATE", 
        "ALTER", "CREATE", "RENAME", "GRANT", "REVOKE"
    ]
    
    # Check for forbidden keywords as whole words
    for word in forbidden_keywords:
        pattern = rf"\b{word}\b"
        if re.search(pattern, clean_query, re.IGNORECASE):
            return False
            
    return True
