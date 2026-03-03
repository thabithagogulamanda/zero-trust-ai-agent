#!/bin/bash
# Initialize Vault for Zero-Trust AI Assignment

export VAULT_ADDR='http://localhost:8200'
export VAULT_TOKEN='root'

# Enable AppRole auth method
echo 'Enabling AppRole...'
vault auth enable approle

# Enable Database secrets engine
echo 'Enabling Database secrets engine...'
vault secrets enable database

# Configure PostgreSQL plugin
echo 'Configuring PostgreSQL plugin...'
vault write database/config/chatbot-db \
    plugin_name=postgresql-database-plugin \
    allowed_roles="chatbot-role" \
    connection_url="postgresql://{{username}}:{{password}}@postgres:5432/chatbot_db?sslmode=disable" \
    username="ai_user" \
    password="ai_pass123"

# Create a dynamic role for temporary DB users
echo 'Creating dynamic DB role...'
vault write database/roles/chatbot-role \
    db_name=chatbot-db \
    creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}'; GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO \"{{name}}\";" \
    default_ttl="5m" \
    max_ttl="10m"

# Create AppRole for the AI agent
echo 'Creating AppRole...'
vault write auth/approle/role/ai-agent \
    secret_id_ttl=60m \
    token_num_uses=10 \
    token_ttl=20m \
    token_max_ttl=60m \
    policies=default

echo 'Vault initialization complete.'
