import os
import json
import socket
import sys
from google.auth.credentials import AnonymousCredentials
from google.cloud import bigquery

# Configure emulator endpoints to mock Google Cloud locally
EMULATOR_HOST = "127.0.0.1"
EMULATOR_PORT = 9060
os.environ["BIGQUERY_EMULATOR_HOST"] = f"http://{EMULATOR_HOST}:{EMULATOR_PORT}"

def verify_emulator_connection(host: str, port: int, timeout: int = 3) -> bool:
    """
    Performs a raw TCP socket connection check before calling the Google SDK.
    Prevents the script from hanging indefinitely when the emulator is offline.
    """
    print(f"[Pre-flight] Verifying network connection to BigQuery emulator at {host}:{port}...")
    try:
        # Resolve the hostname to an IP address first (Checks host file configurations)
        ip_address = socket.gethostbyname(host)
        print(f"[Pre-flight] DNS Resolution Success: '{host}' mapped to target IP: {ip_address}")
    except socket.gaierror:
        print(f"\n[FATAL ERROR] DNS Resolution Failed for '{host}'.")
        print("Your Windows machine does not know what 'localgcp.com' is.")
        print("FIX: Add '127.0.0.1 localgcp.com' to your Windows hosts file at:")
        print(r"     C:\Windows\System32\drivers\etc\hosts")
        return False

    try:
        # Create a raw socket block to attempt a port connection
        with socket.create_connection(('127.0.0.1', port), timeout=timeout):
            print("[Pre-flight] Connection Verified! The target BigQuery port is open and listening.")
            return True
    except (socket.timeout, ConnectionRefusedError):
        print(f"\n[FATAL ERROR] Network connection refused on port {port} at IP {ip_address}.")
        print("The emulator endpoint address is known, but no service is listening on that port.")
        print("FIX: Ensure your local BigQuery emulator Docker container is started and active.")
        print(f"     Run: docker ps | grep {port} to verify port maps.")
        return False

def seed_local_gcp():
    # 1. Run Pre-flight network validation tests
    if not verify_emulator_connection(EMULATOR_HOST, EMULATOR_PORT):
        print("\nAborting database initialization pipeline due to missing target infrastructure connection.")
        sys.exit(1)

    # 2. Proceed with Client Initialization knowing the network route is alive
    print("\nInitializing Google BigQuery Client profile...")
    client = bigquery.Client(project="local-project-id", credentials=AnonymousCredentials())

    dataset_id = "customer_support_ds"
    table_id = "raw_ledger"
    full_table_path = f"{dataset_id}.{table_id}"

    # 1. Load the structured JSON records first
    if not os.path.exists("structured_ledger.json"):
        print("Error: 'structured_ledger.json' missing. Run build_dataset.py first.")
        sys.exit(1)

    with open("structured_ledger.json", "r", encoding="utf-8") as f:
        records = json.load(f)

    print(f"Loaded {len(records)} records. Initializing combined setup script...")

    # 2. Build a unified schema creation query string
    setup_query = f"""
    CREATE SCHEMA IF NOT EXISTS `{dataset_id}`;

    CREATE TABLE IF NOT EXISTS `{full_table_path}` (
        ticket_id STRING NOT NULL,
        customer_id STRING NOT NULL,
        language_iso STRING NOT NULL,
        file_reference_path STRING NOT NULL,
        ingestion_timestamp STRING NOT NULL,
        priority_score INTEGER NOT NULL
    );
    """

    print("Applying schema catalog structures...")
    client.query(setup_query).result()
    print("Schema layout applied successfully.")

    # 3. Stream data using explicitly formatted raw SQL values
    print(f"Publishing records to {full_table_path}...")

    # We batch records into a single query to minimize session loss
    value_rows = []
    for r in records:
        # Escape single quotes in text data to prevent syntax breaking
        ticket = r["ticket_id"].replace("'", "''")
        customer = r["customer_id"].replace("'", "''")
        lang = r["language_iso"].replace("'", "''")
        path = r["file_reference_path"].replace("'", "''")
        ts = r["ingestion_timestamp"].replace("'", "''")
        score = int(r["priority_score"])

        value_rows.append(f"('{ticket}', '{customer}', '{lang}', '{path}', '{ts}', {score})")

    # Combine into a clean multi-value INSERT block
    all_values = ",\n".join(value_rows)
    insert_query = f"INSERT INTO `{full_table_path}` VALUES {all_values};"

    # Execute inside the active catalog thread
    client.query(insert_query).result()
    print("Publishing complete via atomic batch strings.")

if __name__ == "__main__":
    seed_local_gcp()
