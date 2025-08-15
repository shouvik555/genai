import os
import streamlit as st
from PyPDF2 import PdfReader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains.question_answering import load_qa_chain
from langchain_community.llms import HuggingFaceEndpoint


# NOTE: prefer community packages (newer paths)
from langchain_community.vectorstores import FAISS
from langchain_huggingface import (
    HuggingFaceEndpointEmbeddings,  # uses your HF API key
    HuggingFaceEmbeddings,            # local, no key (fallback)
    HuggingFaceEndpoint
)
from langchain_openai import ChatOpenAI

st.header("My Chatbot")

# --- Sidebar: keys & upload ---
with st.sidebar:
    st.title("Your Documents")
    file = st.file_uploader("Upload a file", type=["pdf", "txt"])
    st.markdown("---")
    hf_token = st.text_input(
        "Hugging Face API Token (HUGGINGFACEHUB_API_TOKEN)",
        type="password",
        value=os.environ.get("HUGGINGFACEHUB_API_TOKEN", "")
    )
    """
    openai_key = st.text_input(
        "OpenAI API Key (OPENAI_API_KEY)",
        type="password",
        value=os.environ.get("OPENAI_API_KEY", "")
    )
    """
    st.caption("Tip: set these as environment variables for convenience.")
    st.markdown("---")

# --- Extract text ---
def extract_text(upload):
    if upload is None:
        return ""
    if upload.type == "application/pdf":
        reader = PdfReader(upload)
        return "\n".join([(p.extract_text() or "") for p in reader.pages])
    elif upload.type == "text/plain":
        return upload.read().decode("utf-8", errors="ignore")
    else:
        st.error("Unsupported file type. Please upload a PDF or text file.")
        return ""

if not file:
    st.info("Upload a PDF or TXT to get started.")
    st.stop()

text = extract_text(file).strip()
if not text:
    st.warning("No text extracted from the file.")
    st.stop()

# --- Split into chunks (slightly smaller/overlap to save tokens) ---
text_splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", " ", ""],
    chunk_size=900,
    chunk_overlap=120,
    length_function=len,
)
chunks = text_splitter.split_text(text)

# --- Embeddings: Hugging Face Inference API (uses your HF key) with local fallback ---
try:
    if not hf_token:
        raise RuntimeError("Missing HUGGINGFACEHUB_API_TOKEN")

    # Good general-purpose sentence embedding model; runs via HF Inference API
    embeddings = HuggingFaceEndpointEmbeddings(
        model="sentence-transformers/all-MiniLM-L6-v2",
        api_key=hf_token,
    )
    emb_backend = "HuggingFace Hub (all-MiniLM-L6-v2)"
except Exception as e:
    st.warning(f"HF Inference not available ({e}). Falling back to local embeddings.")
    # Local CPU embedding—no key required; slower first run due to model download
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )
    emb_backend = "Local (all-MiniLM-L6-v2)"

# --- Vector store ---
vector_store = FAISS.from_texts(chunks, embeddings)
st.success(f"Vector store ready. Embeddings backend: {emb_backend}")

# --- Query ---
user_question = st.text_input("Ask a question about your document", key="query")

if user_question:
    # Retrieve a few chunks to keep prompt small (cheaper)
    match = vector_store.similarity_search(user_question, k=4)
    st.write(match)  # optional: show retrieved chunks

    # --- LLM: keep OpenAI for now (you can replace later) ---
    #if not openai_key:
    #    st.error("OpenAI key missing. Provide it in the sidebar to get an answer.")
    #    st.stop()

    # LLM: Hugging Face endpoint (Llama 3 8B Instruct example)
    llm = HuggingFaceEndpoint(
        repo_id="meta-llama/Meta-Llama-3-8B-Instruct",
        huggingfacehub_api_token=hf_token,
        temperature=0.1,
        max_new_tokens=600
    )

    chain = load_qa_chain(llm, chain_type="stuff")
    response = chain.run(question=user_question, input_documents=match)
    st.subheader("Answer")
    st.write(response)
