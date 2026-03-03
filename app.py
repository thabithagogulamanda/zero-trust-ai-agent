from flask import Flask, render_template, request, jsonify
from db_tools import (
    query_user_data,
    get_empty_tables,
    store_chat_history,
    query_all_data
)

from groq import Groq
import requests

# ==============================
# VAULT CONFIG
# ==============================
VAULT_ADDR = "http://localhost:8200"
ROLE_ID = "5917d289-c932-2c35-233e-96c3a033f3fb"
SECRET_ID = "433d7e32-ce53-9082-a400-58003b17a05c"

app = Flask(__name__)

# ==============================
# 🔐 Get Groq API Key (JIT)
# ==============================
def get_groq_api_key():

    try:
        print("🔐 Logging into Vault...")

        login_payload = {
            "role_id": ROLE_ID,
            "secret_id": SECRET_ID
        }

        login = requests.post(
            f"{VAULT_ADDR}/v1/auth/approle/login",
            json=login_payload,
            timeout=5
        )

        login.raise_for_status()

        client_token = login.json()["auth"]["client_token"]

        print("✅ Vault login success")

        headers = {"X-Vault-Token": client_token}

        secret = requests.get(
            f"{VAULT_ADDR}/v1/secret/data/groq",
            headers=headers,
            timeout=5
        )

        secret.raise_for_status()

        print("✅ Groq key fetched from Vault")

        return secret.json()["data"]["data"]["api_key"]

    except Exception as e:
        print("❌ Vault Error:", str(e))
        raise Exception("Vault Authentication Failed")


# ==============================
# 💬 Chat Function
# ==============================
def chat(user_input):

    try:
        user_input_clean = user_input.strip()

        if user_input_clean.lower() == "empty tables":
            empty_tables = get_empty_tables()
            return f"Empty tables: {empty_tables}"

        elif user_input_clean.lower() == "history":
            history = query_all_data()
            if not history:
                return "No chat history found."
            return "\n".join(
                [f"User: {row[1]} | Bot: {row[2]}" for row in history]
            )

        else:
            print("🤖 Calling Groq model...")

            # 🔐 JIT API Key Fetch
            api_key = get_groq_api_key()
            client = Groq(api_key=api_key)

            completion = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "user", "content": user_input_clean}
                ]
            )

            bot_response = completion.choices[0].message.content

            print("✅ Groq responded")

            store_chat_history(user_input_clean, bot_response)

            return bot_response

    except Exception as e:
        print("❌ Chat Error:", str(e))
        return "Internal Server Error"


# ==============================
# 🌐 Routes
# ==============================
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat_api():
    try:
        user_input = request.json["message"]
        response = chat(user_input)
        return jsonify({"response": response})
    except Exception as e:
        print("❌ API Error:", str(e))
        return jsonify({"response": "Server Error"})


if __name__ == "__main__":
    app.run(debug=True)