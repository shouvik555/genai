# /opt/genai/uploader.py
import os, shutil, time, io
import streamlit as st
import boto3
from PyPDF2 import PdfReader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
INDEX_PATH = "/app/vector_store"   # mounted from host
S3_BUCKET = os.environ.get("S3_BUCKET", "")
S3_PREFIX = os.environ.get("S3_PREFIX", "faiss-index")

st.header("📄 Document Uploader")

file = st.file_uploader("Upload PDF or TXT", type=["pdf", "txt"])
if file:
    if file.type == "application/pdf":
        reader = PdfReader(file)
        text = "\n".join([(p.extract_text() or "") for p in reader.pages])
    else:
        text = file.read().decode("utf-8", errors="ignore")

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_text(text)

    embeddings = OpenAIEmbeddings(api_key=OPENAI_API_KEY)

    vs = FAISS.from_texts(chunks, embeddings)
    os.makedirs(INDEX_PATH, exist_ok=True)
    vs.save_local(INDEX_PATH)
    st.success(f"FAISS index saved to {INDEX_PATH}")

    # ---- Upload to S3 for durability ----
    if S3_BUCKET:
        archive = "/tmp/faiss_index"
        shutil.make_archive(archive, "gztar", INDEX_PATH)
        tgz = archive + ".tar.gz"
        s3 = boto3.client("s3", region_name=os.environ.get("AWS_REGION", None))
        key = f"{S3_PREFIX}/faiss_index_{int(time.time())}.tar.gz"
        latest_key = f"{S3_PREFIX}/latest.txt"
        s3.upload_file(tgz, S3_BUCKET, key)
        s3.put_object(Bucket=S3_BUCKET, Key=latest_key, Body=key.encode())
        st.info(f"Uploaded {key} and updated {latest_key}")
