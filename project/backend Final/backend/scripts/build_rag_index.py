"""
Build the RAG embeddings file ONCE (10,000 cases with BAAI/bge-m3).

Run from the backend folder (venv active):
    python scripts/build_rag_index.py

- First run downloads the bge-m3 model (~2.2 GB).
- On a laptop CPU it can take 10-30 minutes. Faster: build it on Colab GPU (see ml_models/README.md)
  and put the .npy file in ml_models/rag_data/.
- Result: ml_models/rag_data/bge_m3_embeddings.npy  (the backend uses RAG only when this file exists)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()
if not os.getenv("GROQ_API_KEY"):
    sys.exit("GROQ_API_KEY is missing in .env (RAG.py needs it when it is imported)")

from app.services.rag import CSV_PATH, EMB_PATH  # noqa: E402

print("Loading bge-m3 (downloads ~2.2 GB the first time)...")
from ml_models import RAG  # noqa: E402

start = time.time()
records = RAG.load_csv_records(CSV_PATH)
print(f"{len(records)} cases -> building embeddings (progress bar below)...")
emb = RAG.get_or_build_embeddings(records, cache_path=EMB_PATH)
print(f"Done: {EMB_PATH}  shape={emb.shape}  ({time.time() - start:.0f} s)")
print("Restart the server: /health should show the RAG as real.")
