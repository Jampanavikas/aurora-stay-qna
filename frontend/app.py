import streamlit as st
import requests

BACKEND_URL = "http://localhost:7860"

st.set_page_config(page_title="AuroraStay QnA", page_icon="🏨", layout="wide")

# Sidebar: retrieval and generation settings sent to the backend
with st.sidebar:
    st.header("⚙️ Parameters")
    k = st.slider("k (chunks to retrieve)", min_value=1, max_value=10, value=5,
                  help="Number of policy chunks fetched from the vector store.")
    temperature = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.0, step=0.1,
                            help="0 gives the same answer every time, which suits policy questions.")
    max_tokens = st.slider("Max tokens", min_value=64, max_value=2048, value=512, step=64,
                           help="Maximum length of the generated answer.")

st.title("🏨 AuroraStay QnA")
st.write("Ask a question about AuroraStay booking, room, refund or guest-conduct policies.")

response_type = st.radio("Response mode", ["Answer only", "Answer + Relevant Chunks"], horizontal=True)

query = st.text_input("Your question",
                      placeholder="e.g., What time is check-in at ASH-CHI Loop, and when is check-out?")

if st.button("Submit", type="primary"):
    if not query.strip():
        st.warning("Please enter a question.")
    else:
        endpoint = "/v1/answer" if response_type == "Answer only" else "/v1/answer_with_relevant_chunks"
        payload = {"query": query, "k": k, "temperature": temperature, "max_tokens": max_tokens}
        try:
            with st.spinner("Searching the policies and writing an answer (a local LLM can take a minute or two)…"):
                response = requests.post(f"{BACKEND_URL}{endpoint}", json=payload, timeout=600)
            if response.status_code == 200:
                result = response.json()
                st.subheader("Answer")
                st.write(result["answer"])
                if response_type != "Answer only":
                    st.subheader("Relevant Chunks")
                    for i, chunk in enumerate(result["relevant_chunks"], start=1):
                        with st.expander(f"Chunk {i}"):
                            st.write(chunk)
            else:
                st.error(f"Unable to get a response from the RAG API. Status code: {response.status_code}")
        except requests.exceptions.RequestException:
            st.error("Unable to connect to the RAG API. Please make sure the backend service is running.")
