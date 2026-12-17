FROM python:3.12-slim-bookworm

WORKDIR /app
COPY . .

RUN pip install --no-cache-dir --upgrade pip

# CPU-only PyTorch keeps the image much smaller than the GPU build
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

RUN pip install --no-cache-dir -r requirements.txt

ENV HF_HOME=/app/huggingface

# Download the embedding model at build time so it is baked into the image
RUN python -c "\
from langchain_huggingface import HuggingFaceEmbeddings; \
HuggingFaceEmbeddings( \
    model_name='HarishMaths/Hotel-Policy-Embedding', \
    model_kwargs={'device': 'cpu'}, \
    encode_kwargs={'normalize_embeddings': True} \
)"

# Never contact Hugging Face at runtime
ENV TRANSFORMERS_OFFLINE=1
ENV HF_HUB_OFFLINE=1

# Local LLM (Ollama) runs on the Codespace host; the container reaches it via --network host
ENV OPENAI_API_BASE=http://localhost:11434/v1
ENV OPENAI_API_KEY=ollama
ENV LLM_MODEL=llama3.1:8b

# 600 s timeout: a CPU-only 8B model can need more than the default 120 s per answer
CMD ["gunicorn", "-w", "1", "--timeout", "600", "-b", "0.0.0.0:7860", "app:rag_api"]
