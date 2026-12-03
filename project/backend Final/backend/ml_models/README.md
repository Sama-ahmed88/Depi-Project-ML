# ml_models: the teammates' models

| File | From | What it does |
|---|---|---|
| `department_llm.py` | department notebook | **Copied as-is.** LLM (Groq) picks one of 6 departments or `Unknown` |
| `asr_service.py` | ASR (Member 1) | **Copied as-is.** Speech-to-text with Groq Whisper Large V3 (cloud, same `GROQ_API_KEY`) |
| `asr_sentiment.py` | sentiment + audio notebook | Notebook code as-is. The backend now uses only its PII masking and MARBERT sentiment (its local Whisper is no longer used). Lines added for the backend are marked `# [backend]` |
| `urgency_zero_shot.py` | zero-shot notebook | Same model, labels and template as the notebook, wrapped in `predict_urgency()` |
| `RAG.py` + `rag_data/` | RAG (Member 2) | **Copied as-is** + the 10,000 cases CSV |
| `sentiment_model/` | **missing: you must add it** | The trained MARBERT model folder |

## How to get `sentiment_model/`

The notebook trains MARBERT but never saves it to a file. Ask whoever has the notebook to add
this cell **at the end, in the same session after training**, run it, and send you the zip:

```python
ft_trained["MARBERT"].save_pretrained("sentiment_model")
ft_tokenizers["MARBERT"].save_pretrained("sentiment_model")
!zip -r sentiment_model.zip sentiment_model
from google.colab import files
files.download("sentiment_model.zip")
```

Unzip it here so you get `ml_models/sentiment_model/config.json` (plus the model files).
Until then the backend uses a mock sentiment.

## RAG (`RAG.py` + `rag_data/`)

- `RAG.py`: **copied as-is** from Member 2. Embeddings: `BAAI/bge-m3`, answer: `openai/gpt-oss-120b` on Groq (same `GROQ_API_KEY`).
- `rag_data/complaints_with_solutions.csv`: the 10,000 past tickets with solutions.
- `rag_data/bge_m3_embeddings.npy`: **must be built once.** Until it exists, the suggested reply is a mock.

### Build the embeddings

**Option A, on your laptop** (slow, 10-30 min on CPU, downloads ~2.2 GB once):
```bash
python scripts/build_rag_index.py
```

**Option B, on Colab GPU** (2-3 min): Runtime -> T4 GPU, upload `RAG.py` and `complaints_with_solutions.csv`, then run:
```python
!pip install -q groq sentence-transformers python-dotenv
import os; os.environ["GROQ_API_KEY"] = "not-needed-for-embeddings"
import RAG
records = RAG.load_csv_records("complaints_with_solutions.csv")
RAG.get_or_build_embeddings(records, cache_path="bge_m3_embeddings.npy")
from google.colab import files; files.download("bge_m3_embeddings.npy")
```
Put the downloaded file in `ml_models/rag_data/` and restart the server.
