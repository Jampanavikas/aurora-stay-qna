# REST API for the AuroraStay RAG system
from flask import Flask, request, jsonify
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from rag_utils import retrieve, rag, DEFAULT_MODEL

EMBED_MODEL = "HarishMaths/Hotel-Policy-Embedding"
VECTORSTORE_PATH = "faiss_index"

rag_api = Flask("Aurora Stay API")

# Load the embedding model and the saved FAISS index ONCE at startup
embeddings = HuggingFaceEmbeddings(
    model_name=EMBED_MODEL,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)
vectorstore = FAISS.load_local(VECTORSTORE_PATH, embeddings, allow_dangerous_deserialization=True)
print(f"Vectors stored: {vectorstore.index.ntotal}")


def read_params(data):
    """Read the shared request parameters, with defaults."""
    return dict(
        k=data.get("k", 5),
        model_name=data.get("model_name", DEFAULT_MODEL),
        temperature=data.get("temperature", 0.0),
        top_p=data.get("top_p", 1.0),
        max_tokens=data.get("max_tokens", 512),
    )


@rag_api.get("/")
def home():
    """Health check."""
    return "Welcome to the Aurora Stay RAG API!"


@rag_api.post("/v1/relevant_chunks")
def relevant_chunks():
    """Body: {"query": "...", "k": 5} -> the top-k retrieved chunks."""
    data = request.get_json()
    query, k = data["query"], data.get("k", 5)
    chunks = retrieve(query=query, k=k, vectorstore=vectorstore)
    return jsonify({"query": query, "k": k, "relevant_chunks": chunks})


@rag_api.post("/v1/answer_with_relevant_chunks")
def answer_with_relevant_chunks():
    """Body: query + optional k, model_name, temperature, top_p, max_tokens -> answer and chunks."""
    data = request.get_json()
    params = read_params(data)
    answer, chunks = rag(query=data["query"], vectorstore=vectorstore, **params)
    return jsonify({"query": data["query"], **params, "relevant_chunks": chunks, "answer": answer})


@rag_api.post("/v1/answer")
def answer():
    """Same body as above -> the answer only."""
    data = request.get_json()
    generated_answer, _ = rag(query=data["query"], vectorstore=vectorstore, **read_params(data))
    return jsonify({"answer": generated_answer})


if __name__ == "__main__":
    rag_api.run(host="0.0.0.0", port=7860)
