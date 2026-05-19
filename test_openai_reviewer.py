import os
from core.reviewer import review_code
from dotenv import load_dotenv

load_dotenv()

def main():
    print("=== Testing Standard review_code(code_chunk) ===")
    
    # Vulnerable, inefficient, and hardcoded secrets Python code
    vulnerable_code = """
import os
import sqlite3

PASSWORD = "admin_super_secret_12345"  # Hardcoded secret

def login_user(username, password):
    # SQL injection vulnerability
    conn = sqlite3.connect("users.db")
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
    cursor.execute(query)
    user = cursor.fetchone()
    
    # Inefficient loop
    users_list = []
    for i in range(10000):
        users_list.append(i)
        
    return user
"""

    if not os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY") == "your_openai_api_key_here":
        print("Error: OPENAI_API_KEY is not set in your .env or system environment.")
        return

    print("Sending vulnerable code block to OpenAI (gpt-4o-mini)...")
    try:
        results = review_code(vulnerable_code)
        print("\nSuccessfully received and parsed JSON output:")
        import json
        print(json.dumps(results, indent=2))
    except Exception as e:
        print(f"Error during OpenAI API call: {e}")

if __name__ == "__main__":
    main()
