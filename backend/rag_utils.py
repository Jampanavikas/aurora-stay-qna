from langchain_openai import ChatOpenAI
import os

# Local LLM served by Ollama through its OpenAI-compatible API
DEFAULT_MODEL = os.getenv("LLM_MODEL", "llama3.1:8b")


# Retrieve the top-k relevant chunks from the vector store
def retrieve(query: str, k: int = 2, vectorstore=None) -> list[str]:
    results = vectorstore.similarity_search(query, k=k)
    return [f"Content:\n{r.page_content}\n\nMetadata:\n{r.metadata}" for r in results]


# Build the hotel-policy prompt and ask the LLM
def generate(query, retrieved_chunks, model):
    prompt = f"""
    You are an assistant for AuroraStay Hotels staff. Answer guest questions using only the
    hotel policy information retrieved below.

    User Query:
    {query}

    Retrieved Policy Information:
    {retrieved_chunks}

    Rules:
    1. Use only information explicitly supported by the retrieved policy information.
    2. Do not use outside knowledge, assumptions, or information not present in the retrieved policy information.
    3. Include all relevant details needed to answer completely: fees, amounts, times, deadlines and property codes.
    4. Do not omit conditions, exceptions, approvals or limits that change the answer.
    5. Focus only on information directly relevant to the user's query.
    6. Do not include unrelated policy information.
    7. Answer the user's specific question directly in the first sentence.
    8. Keep the answer concise, clear and easy for front-desk staff to read out.
    9. Do not invent fees, refunds, times, amenities, exceptions or property-specific rules.
    10. If the information is insufficient, say:
        "The available policy documents do not contain enough information to answer this question."
        If the retrieved information conflicts, clearly mention the conflict.

    Answer:
    """
    return model.invoke(prompt)


# Full RAG pipeline: retrieve, then generate
def rag(query: str, k: int = 5, model_name: str = DEFAULT_MODEL, temperature: float = 0.0,
        top_p: float = 1.0, max_tokens: int = 512, vectorstore=None):
    model = ChatOpenAI(
        model=model_name,
        temperature=temperature,
        top_p=top_p,
        max_tokens=max_tokens,
        openai_api_key=os.getenv("OPENAI_API_KEY", "ollama"),                       # Ollama ignores the key
        openai_api_base=os.getenv("OPENAI_API_BASE", "http://localhost:11434/v1"),  # Ollama endpoint
    )
    retrieved_chunks = retrieve(query=query, k=k, vectorstore=vectorstore)
    answer = generate(query=query, retrieved_chunks=retrieved_chunks, model=model)
    return answer.content, retrieved_chunks
