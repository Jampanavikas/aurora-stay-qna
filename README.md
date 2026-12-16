# AuroraStay QnA (RAG) - deployment

Internal POC: hotel staff ask policy questions and get answers grounded in the AuroraStay policy documents.

- `backend/`: Flask + Gunicorn REST API (port 7860), FAISS index, local LLM via Ollama
- `frontend/`: Streamlit UI (port 8501)

## Run in GitHub Codespaces (4-core recommended: llama3.1:8b needs about 6 GB RAM)

```bash
# 1. Local LLM on the Codespace host
curl -fsSL https://ollama.com/install.sh | sh
(ollama serve > /tmp/ollama.log 2>&1 &) && sleep 5 && ollama pull llama3.1:8b

# 2. Build the images
cd backend && docker build -t aurora-backend . && cd ..
cd frontend && docker build -t aurora-frontend . && cd ..

# 3. Run the backend (terminal 1), then the frontend (terminal 2)
docker run --name backend --network host aurora-backend
docker run --name frontend --network host aurora-frontend
```

Set ports **7860** and **8501** to **Public** in the Ports tab. Delete the Codespace when finished.
