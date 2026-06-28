import os
from google.auth.credentials import AnonymousCredentials
from google.cloud import bigquery

os.environ["BIGQUERY_EMULATOR_HOST"] = "http://127.0.0.1:9060"

def read_local_data():
    client = bigquery.Client(project="local-project-id", credentials=AnonymousCredentials())

    print("Reading data from explicit mock catalog...")
    try:
        # 1. Get total record count
        count_query = 'SELECT COUNT(*) as total FROM main."customer_support_ds.raw_ledger"'
        counts = client.query(count_query).result()
        for row in counts:
            print(f"✅ Total documents found in local BigQuery: {row.total}\n")

        # 2. Extract and preview data rows
        preview_query = 'SELECT * FROM main."customer_support_ds.raw_ledger" LIMIT 3'
        rows = client.query(preview_query).result()

        print("--- Document Preview ---")
        for row in rows:
            print(dict(row))

    except Exception as e:
        print(f"❌ Failed to extract documents: {e}")

if __name__ == "__main__":
    read_local_data()
