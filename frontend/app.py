import re
import time

import requests
import streamlit as st

BACKEND_URL = "http://localhost:7860"

MODELS = {
    "llama3.1:8b": "Llama 3.1 8B (most accurate)",
    "llama3.2:3b": "Llama 3.2 3B (faster)",
}
DOC_NAMES = {
    "booking_terms_and_cancellation_policy": "Booking & Cancellation",
    "refunds_and_additional_charges_guide": "Refunds & Charges",
    "room_and_property_information": "Rooms & Properties",
    "guest_conduct_accessibility_and_resolution_guidelines": "Conduct & Accessibility",
}
EXAMPLES = [
    "What is the cancellation deadline for a flexible rate booking?",
    "What time is check-in and check-out at ASH-CHI Loop?",
    "Do I pay a pet fee for a service dog?",
    "My card still shows a pending hold after checkout. Was I charged twice?",
]

st.set_page_config(page_title="AuroraStay Policy Assistant", page_icon="🏨", layout="centered")

st.markdown("""
<style>
.block-container {padding-top: 3.5rem; max-width: 820px;}
.hero {background: linear-gradient(135deg, #0f3d5e 0%, #1f6f8b 60%, #3fa7a3 100%);
       color: #fff; padding: 1.4rem 1.6rem; border-radius: 16px; margin-bottom: 1.2rem;}
.hero h1 {color: #fff; font-size: 1.7rem; margin: 0 0 .3rem 0; padding: 0;}
.hero p {color: #e3f1f4; margin: 0; font-size: .97rem;}
.meta {color: #6b7a86; font-size: .8rem; margin-top: .4rem;}
.status {display: inline-block; padding: .2rem .6rem; border-radius: 999px; font-size: .8rem; font-weight: 600;}
.status.ok {background: #e3f6ec; color: #1b7a43;}
.status.down {background: #fde8e8; color: #b42318;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=30, show_spinner=False)
def backend_online() -> bool:
    try:
        return requests.get(f"{BACKEND_URL}/", timeout=5).status_code == 200
    except requests.exceptions.RequestException:
        return False


def parse_chunk(chunk: str) -> tuple[str, str]:
    """Split the backend's 'Content: ... Metadata: {...}' string into (document name, text)."""
    text = chunk.split("Content:", 1)[-1].split("\n\nMetadata:", 1)[0].strip()
    match = re.search(r"aurorastay_(\w+)\.pdf", chunk)
    doc = DOC_NAMES.get(match.group(1), match.group(1).replace("_", " ").title()) if match else "Policy document"
    return doc, text


SEPARATOR = re.compile(r"^\|[\s:|-]+\|$")


def md_safe(text: str) -> str:
    """Escape $ so Streamlit shows amounts like $50 instead of reading them as LaTeX math."""
    return text.replace("$", "\\$")


def fix_tables(text: str) -> str:
    """A chunk can start in the middle of a table. Give header-less table rows an empty header so they render."""
    lines, out, i = text.split("\n"), [], 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            block = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i].strip())
                i += 1
            if len(block) < 2 or not SEPARATOR.match(block[1]):
                cols = max(block[0].count("|") - 1, 1)
                block = ["|" + " |" * cols, "|" + "---|" * cols] + block
            out += [""] + block + [""]
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out)


def show_sources(chunks: list[str], expanded: bool) -> None:
    with st.expander(f"📚 Sources ({len(chunks)} policy passages)", expanded=expanded):
        for i, chunk in enumerate(chunks, start=1):
            doc, text = parse_chunk(chunk)
            with st.container(border=True):
                st.badge(f"{i} · {doc}", icon=":material/description:", color="blue")
                text = re.sub(r"^#{1,6}\s*(.+)$", r"**\1**", text, flags=re.M)  # headings -> bold labels
                st.markdown(md_safe(fix_tables(text)))


def show_answer(msg: dict, latest: bool = False) -> None:
    st.markdown(md_safe(msg["content"]))
    st.markdown(f"<div class='meta'>⏱ {msg['seconds']:.0f}s · {msg['model']} · k = {msg['k']}</div>",
                unsafe_allow_html=True)
    if msg.get("chunks"):
        show_sources(msg["chunks"], expanded=latest)


# ------------------------------------------------------------------ Sidebar
with st.sidebar:
    st.markdown("### 🏨 AuroraStay")
    online = backend_online()
    st.markdown(f"<span class='status {'ok' if online else 'down'}'>"
                f"{'● API online' if online else '● API offline'}</span>", unsafe_allow_html=True)

    st.markdown("#### Response mode")
    response_type = st.segmented_control(
        "Response mode", ["Answer only", "Answer + Relevant Chunks"],
        default="Answer + Relevant Chunks", label_visibility="collapsed",
        help="Show the policy passages the answer was based on.")
    response_type = response_type or "Answer only"

    st.markdown("#### Model")
    model_name = st.selectbox("Model", list(MODELS), format_func=MODELS.get, label_visibility="collapsed")

    with st.expander("Advanced settings"):
        k = st.slider("Passages to retrieve (k)", 1, 10, 5,
                      help="More passages give the model more context but make the prompt longer.")
        temperature = st.slider("Temperature", 0.0, 1.0, 0.0, 0.1,
                                help="0 gives the same answer every time, which suits policy questions.")
        max_tokens = st.slider("Max answer length (tokens)", 64, 2048, 512, 64)

    st.divider()
    if st.button("🗑 Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
    st.caption("Answers come only from AuroraStay's booking, refund, room and guest-conduct policies. "
               "Always confirm property-specific details with the reservation record.")

# ------------------------------------------------------------------ Main area
st.markdown("""
<div class="hero">
  <h1>AuroraStay Policy Assistant</h1>
  <p>Instant, source-backed answers on bookings, cancellations, refunds, rooms, pets and guest conduct.</p>
</div>
""", unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []

query = st.chat_input("Ask about a booking, refund, room or policy…", disabled=not online)
query = query or st.session_state.pop("pending", None)

if not st.session_state.messages and not query:
    st.markdown("**Try a question:**")
    cols = st.columns(2)
    for i, example in enumerate(EXAMPLES):
        if cols[i % 2].button(example, key=f"ex{i}", use_container_width=True):
            st.session_state.pending = example
            st.rerun()

history = st.session_state.messages
for i, msg in enumerate(history):
    with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "🏨"):
        if msg["role"] == "user":
            st.markdown(md_safe(msg["content"]))
        else:
            show_answer(msg, latest=(i == len(history) - 1 and not query))

if not online:
    st.error("The RAG API is not reachable. Start the backend container, then refresh this page.")

if query:
    st.session_state.messages.append({"role": "user", "content": query})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(md_safe(query))

    with st.chat_message("assistant", avatar="🏨"):
        endpoint = "/v1/answer" if response_type == "Answer only" else "/v1/answer_with_relevant_chunks"
        payload = {"query": query, "k": k, "model_name": model_name,
                   "temperature": temperature, "max_tokens": max_tokens}
        start = time.time()
        try:
            with st.spinner("Searching the policies and writing an answer… a CPU-hosted model can take 1–2 minutes."):
                response = requests.post(f"{BACKEND_URL}{endpoint}", json=payload, timeout=600)
            if response.status_code == 200:
                result = response.json()
                msg = {"role": "assistant", "content": result["answer"], "chunks": result.get("relevant_chunks"),
                       "seconds": time.time() - start, "model": model_name, "k": k}
                st.session_state.messages.append(msg)
                show_answer(msg, latest=True)
            else:
                st.error(f"The RAG API returned an error (status {response.status_code}). Please try again.")
        except requests.exceptions.Timeout:
            st.error("The answer took too long. Try the faster model or a smaller k.")
        except requests.exceptions.RequestException:
            st.error("Unable to connect to the RAG API. Please make sure the backend service is running.")
