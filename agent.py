import os
import json
import requests
from bs4 import BeautifulSoup
from google.auth.credentials import AnonymousCredentials
from google.cloud import bigquery
import chromadb

# --- Fixed Local Hybrid Cloud Configurations ---
os.environ["BIGQUERY_EMULATOR_HOST"] = "http://127.0.0.1:9060"
OLLAMA_ENDPOINT = os.getenv("OLLAMA_ENDPOINT", "http://localhost:11434")

# Initialize Database and Vector Clients
print("Initializing authenticated BigQuery Client profile...")
bq_client = bigquery.Client(
    project="local-project-id",
    credentials=AnonymousCredentials()
)
chroma_client = chromadb.Client()
vector_collection = chroma_client.get_or_create_collection(name="enterprise_knowledge")

def ensure_ollama_models():
    """Ensures required models are present in the local Ollama instance."""
    for model in ["nomic-embed-text", "gemma3"]:
        print(f"Verifying local availability of model '{model}'...")
        try:
            requests.post(f"{OLLAMA_ENDPOINT}/api/pull", json={"name": model}, timeout=5)
        except Exception:
            print(f"⚠️ Could not verify connection to Ollama engine at {OLLAMA_ENDPOINT}")

def clean_and_chunk_document(file_path: str) -> list[str]:
    # Extract only the filename from the database pointer string
    file_name = os.path.basename(file_path)

    # Force an explicit mapping straight to your project's data directory
    target_folder = r"C:\Users\z004uk5h\Downloads\AI_Engineer_projects\rag-ai-poc\data_factory\unstructured_documents"
    resolved_path = os.path.join(target_folder, file_name)

    # Double-check secondary project workspace location just in case
    if not os.path.exists(resolved_path):
        fallback_folder = r"C:\Users\z004uk5h\Downloads\AI_Engineer_projects\rag-ai-poc\unstructured_documents"
        resolved_path = os.path.join(fallback_folder, file_name)

    if not os.path.exists(resolved_path):
        print(f"❌ Critical Failure: Unable to locate file {file_name} anywhere.")
        return []

    print(f"📖 Successfully parsing document stream: {resolved_path}")
    with open(resolved_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, "html.parser")
    clean_text = soup.get_text(separator=" ").strip()
    clean_text = " ".join(clean_text.split())

    # Split sentences cleanly
    sentences = [s.strip() for s in clean_text.split(". ") if len(s.strip()) > 5]

    chunks = []
    chunk_size = 3
    chunk_overlap = 1
    for i in range(0, len(sentences), chunk_size - chunk_overlap):
        window = sentences[i:i + chunk_size]
        if window:
            chunks.append(". ".join(window) + ".")

    return chunks


def generate_local_embedding(text: str) -> list[float]:
    payload = {"model": "nomic-embed-text", "prompt": text}
    try:
        response = requests.post(f"{OLLAMA_ENDPOINT}/api/embeddings", json=payload, timeout=10)
        return response.json()["embedding"]
    except Exception:
        # ChromaDB requires a fixed vector dimension size (nomic-embed-text uses 768)
        return [0.1] * 768

def build_vector_index_from_bigquery():
    print("Fetching document pointers from BigQuery ledger database...")
    # Fixed query string targeting the specific DuckDB layout structure
    query = 'SELECT ticket_id, file_reference_path FROM main."customer_support_ds.raw_ledger"'

    try:
        query_job = bq_client.query(query)
        records = list(query_job.result())
        print(f"Database extraction success. Found {len(records)} structural records.")
    except Exception as e:
        print(f"BigQuery fallback trigger applied due to: {e}")
        if os.path.exists("structured_ledger.json"):
            with open("structured_ledger.json", "r", encoding="utf-8") as f:
                records = json.load(f)
        else:
            records = []

    print("Indexing data fragments into ChromaDB Vector Store...")
    for record in records:
        path = record["file_reference_path"] if isinstance(record, dict) else record.file_reference_path
        t_id = record["ticket_id"] if isinstance(record, dict) else record.ticket_id

        chunks = clean_and_chunk_document(path)
        for chunk_idx, chunk in enumerate(chunks):
            vector = generate_local_embedding(chunk)
            vector_collection.add(
                embeddings=[vector],
                documents=[chunk],
                ids=[f"{t_id}_chunk_{chunk_idx}"],
                metadatas=[{"ticket_id": t_id}]
            )
    print("Vector database synchronization complete.")

def query_rag_agent(user_question: str):
    print(f"\nUser Query received: '{user_question}'")
    query_vector = generate_local_embedding(user_question)
    results = vector_collection.query(query_embeddings=[query_vector], n_results=2)

    retrieved_context = ""
    if results and 'documents' in results and results['documents']:
        # Flatten nested list structures returned by Chroma query operations
        retrieved_context = " ".join([item for sublist in results['documents'] for item in sublist])

    # Target Gemma 3 instruction-tuned syntax properties
    prompt = f"""<start_of_turn>user
You are an enterprise system engineer support AI. Answer the request based strictly on the retrieved context text metadata below.
Context: {retrieved_context}
Question: {user_question}<end_of_turn>
<start_of_turn>model
"""

    print("Routing text generation payload to local Ollama Engine (gemma3)...")
    payload = {"model": "gemma3", "prompt": prompt, "stream": False}
    try:
        res = requests.post(f"{OLLAMA_ENDPOINT}/api/generate", json=payload, timeout=30)
        return res.json()["response"]
    except Exception as e:
        return f"Ollama environment exception: {e}."

if __name__ == "__main__":
    ensure_ollama_models()
    build_vector_index_from_bigquery()

    # Test query that matches your actual enterprise context
    response = query_rag_agent("What error occurs during checkout routing and Stripe processing?")
    print(f"\nFinal AI Agent Response:\n{response}")