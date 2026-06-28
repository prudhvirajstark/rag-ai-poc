import os
import json
import random
import pandas as pd
from faker import Faker

# Windows System Environment Configuration Patches
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# Initialize Multi-language Generators
fake_de = Faker('de_DE')
fake_en = Faker('en_US')

DOCS_DIR = "unstructured_documents"
os.makedirs(DOCS_DIR, exist_ok=True)

def fetch_local_enterprise_data():
    """
    Returns high-fidelity, production-realistic corporate text vectors completely offline.
    Bypasses unstable third-party API dependencies and corporate firewalls entirely.
    """
    print("Loading self-contained enterprise text assets (Air-Gapped Mode)...")

    local_data = {
        "de": [
            "Kritischer Systemabsturz nach Einspielung des SAP-ERP Patches v4.2. Die Datenbank blockiert Schreibzugriffe.",
            "Fehlermeldung 500 im Bezahlvorgang des Kundenportals. Kreditkartenabwicklungen brechen unvorhergesehen ab.",
            "Datenschutzanfrage bzgl. DSGVO: Bitte löschen Sie mein Kundenkonto inklusive aller Rechnungsdaten permanent.",
            "Anfrage zur Anpassung des Rahmenvertrags für die Cloud-Sicherheitsarchitektur am Standort Frankfurt."
        ],
        "en": [
            "Critical system failure encountered post deployment of microservice v1.9. Database pool is exhausted.",
            "HTTP 502 Bad Gateway during checkout routing. Stripe token processing is intermittently failing.",
            "GDPR Compliance ticket: Requesting a full data export of all tracking parameters logged under this account.",
            "Request for Proposal (RFP) regarding our multi-region enterprise Kubernetes cluster migration roadmap."
        ]
    }
    return local_data

def generate_hybrid_dataset(count=100):
    text_pool = fetch_local_enterprise_data()
    structured_records = []

    print(f"Generating {count} bilingual hybrid records from local matrices...")
    for i in range(count):
        lang = random.choice(["de", "en"])
        faker_env = fake_de if lang == "de" else fake_en

        # Pull text baseline from our bulletproof local pool
        base_unstructured_text = random.choice(text_pool[lang])

        ticket_id = f"TICK-{2000 + i}"
        customer_id = f"CUST-{random.randint(1000, 4999)}"
        customer_name = faker_env.name()
        customer_email = faker_env.email()
        customer_phone = faker_env.phone_number()
        customer_iban = fake_de.iban() # Keep IBAN standard European

        salutation = "Hallo Support-Team," if lang == "de" else "Hi Support Team,"
        footer = "Mit freundlichen Grüßen," if lang == "de" else "Best regards,"

        # Construct messy, unstructured corporate email content
        raw_document_text = f"""
        <html>
            <body>
                <h2>[SYSTEM_METADATA: ORIGIN={lang.upper()} PROTOCOL=INBOUND]</h2>
                <p>{salutation}</p>
                <p><b>Issue Background Material:</b> {base_unstructured_text}</p>
                <p>Please log this transaction and verify my data structures inside the core register.</p>
                <hr>
                <h3>Customer Account Details:</h3>
                <ul>
                    <li>Account Holder: {customer_name}</li>
                    <li>Contact Channel: {customer_email} / {customer_phone}</li>
                    <li>Settlement Route: {customer_iban}</li>
                </ul>
                <p>{footer}<br>{customer_name}</p>
            </body>
        </html>
        """

        # Save unstructured file to disk
        file_path = os.path.join(DOCS_DIR, f"{ticket_id}_document.html")
        with open(file_path, "w", encoding="utf-8") as doc_file:
            doc_file.write(raw_document_text.strip())

        # Build clean structured tracking ledger
        structured_records.append({
            "ticket_id": ticket_id,
            "customer_id": customer_id,
            "language_iso": lang,
            "file_reference_path": file_path,
            "ingestion_timestamp": pd.Timestamp.now().isoformat(),
            "priority_score": random.randint(1, 5)
        })
        print(f"Generated {i + 1} bilingual hybrid records from local matrices...")

    # Save tracking index to JSON
    with open("structured_ledger.json", "w", encoding="utf-8") as f:
        json.dump(structured_records, f, ensure_ascii=False, indent=4)

    print("\nExecution complete!")
    print(f"-> Unstructured document workspace: .\\{DOCS_DIR}\\")
    print("-> Structured control database ledger: .\\structured_ledger.json")

if __name__ == "__main__":
    generate_hybrid_dataset(100)
