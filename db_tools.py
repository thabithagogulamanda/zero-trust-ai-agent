# ==============================
# Imports (Top lo undali)
# ==============================
from dotenv import load_dotenv
import os
import requests
import psycopg2

# ==============================
# Load .env file
# ==============================
load_dotenv()

VAULT_ADDR = os.getenv("VAULT_ADDR")
ROLE_ID = os.getenv("VAULT_ROLE_ID")
SECRET_ID = os.getenv("VAULT_SECRET_ID")

# ==============================
# Vault Login
# ==============================
def get_vault_token():
    url = f"{VAULT_ADDR}/v1/auth/approle/login"
    payload = {
        "role_id": ROLE_ID,
        "secret_id": SECRET_ID
    }

    resp = requests.post(url, json=payload)
    resp.raise_for_status()
    return resp.json()["auth"]["client_token"]

# ==============================
# Get Dynamic DB Credentials
# ==============================
def get_db_creds():
    token = get_vault_token()
    url = f"{VAULT_ADDR}/v1/database/creds/chatbot-role"
    headers = {"X-Vault-Token": token}

    resp = requests.get(url, headers=headers)
    resp.raise_for_status()

    creds = resp.json()["data"]
    return creds["username"], creds["password"]

# ==============================
# Create DB Connection (Reusable)
# ==============================
def get_connection():
    username, password = get_db_creds()
    return psycopg2.connect(
        dbname="chatbot_db",
        user=username,
        password=password,
        host="localhost",
        port=5432
    )

# ==============================
# Store Chat History
# ==============================
def store_chat_history(user_input, bot_response):
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            "INSERT INTO chat_history (user_input, bot_response) VALUES (%s, %s)",
            (user_input, bot_response)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        print("Error storing chat:", e)

    cur.close()
    conn.close()

# ==============================
# Fetch All Data
# ==============================
def query_all_data():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM chat_history;")
    data = cur.fetchall()

    cur.close()
    conn.close()
    return data

# ==============================
# Fetch Specific User
# ==============================
def query_user_data(user_id):
    conn = get_connection()
    cur = conn.cursor()

    try:
        if user_id is None:
            cur.execute("SELECT * FROM chat_history;")
        else:
            cur.execute("SELECT * FROM chat_history WHERE id=%s", (user_id,))
        data = cur.fetchall()
    except Exception as e:
        print("Query error:", e)
        data = []

    cur.close()
    conn.close()
    return data

# ==============================
# Empty Tables Check
# ==============================
def get_empty_tables():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema='public';
    """)
    tables = cur.fetchall()

    empty_tables = []

    for table in tables:
        cur.execute(f"SELECT COUNT(*) FROM {table[0]}")
        count = cur.fetchone()[0]
        if count == 0:
            empty_tables.append(table[0])

    cur.close()
    conn.close()
    return empty_tables

# ==============================
# Fetch OpenAI API Key from Vault
# ==============================
def get_openai_api_key():
    token = get_vault_token()
    url = f"{VAULT_ADDR}/v1/secret/data/openai"
    headers = {"X-Vault-Token": token}

    resp = requests.get(url, headers=headers)
    resp.raise_for_status()

    return resp.json()["data"]["data"]["api_key"]