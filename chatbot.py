# /opt/genai/chatbot.py
import os, shutil
import streamlit as st
import boto3
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.chains.question_answering import load_qa_chain

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
INDEX_PATH = "/app/vector_store"
S3_BUCKET = os.environ.get("S3_BUCKET", "")
S3_PREFIX = os.environ.get("S3_PREFIX", "faiss-index")

st.header("💬 Shouvik's Resume Chatbot")

def ensure_index():
    # if local index missing, restore from S3
    if not os.path.exists(INDEX_PATH) or not os.listdir(INDEX_PATH):
        if not S3_BUCKET:
            return
        s3 = boto3.client("s3", region_name=os.environ.get("AWS_REGION", None))
        latest_key = f"{S3_PREFIX}/latest.txt"
        obj = s3.get_object(Bucket=S3_BUCKET, Key=latest_key)
        key = obj["Body"].read().decode().strip()
        tgz = "/tmp/faiss_index.tar.gz"
        s3.download_file(S3_BUCKET, key, tgz)
        shutil.unpack_archive(tgz, INDEX_PATH)

ensure_index()

embeddings = OpenAIEmbeddings(api_key=OPENAI_API_KEY)
vector_store = FAISS.load_local(INDEX_PATH, embeddings, allow_dangerous_deserialization=True)

q = st.text_input("Ask a question about Shouvik's career or skills:")
if q:
    matches = vector_store.similarity_search(q, k=4)
    llm = ChatOpenAI(api_key=OPENAI_API_KEY, temperature=0, max_tokens=700, model="gpt-4o-mini")
    chain = load_qa_chain(llm, chain_type="stuff")
    answer = chain.run(question=q, input_documents=matches)
    st.subheader("Answer")
    st.write(answer)
