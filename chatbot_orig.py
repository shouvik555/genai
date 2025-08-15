import os
import streamlit as st
from PyPDF2 import PdfReader
from langchain.text_splitter import  RecursiveCharacterTextSplitter
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import FAISS
from langchain.chains.question_answering import load_qa_chain
from langchain.chat_models import ChatOpenAI

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
# Upload Files
st.header("My Chatbot")
with st.sidebar:
    st.title("Your Documents")
    file = st.file_uploader("Upload a file", type=["pdf", "txt", "docx"])

#Extract text from the uploaded file
if file is not None:
    if file.type == "application/pdf":
        reader = PdfReader(file)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
    elif file.type == "text/plain":
        text = file.read().decode("utf-8")
    else:
        st.error("Unsupported file type. Please upload a PDF or text file.")
        text = ""

    #st.text_area("Document Content", value=text, height=300)

    # Split the text into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        separators="\n",
        chunk_size=1000,
        chunk_overlap=150,
        length_function=len
    )

    chunks = text_splitter.split_text(text)
    #st.write(chunks)

    #genrating embeddings
    embeddings = OpenAIEmbeddings(openai_api_key=OPENAI_API_KEY)

    #create a vector store - FAISS
    vector_store = FAISS.from_texts(chunks, embeddings)

    # get user query
    user_question=st.text_input("Ask a question about your document", key="query")

    # do similarity search
    if user_question:
        match = vector_store.similarity_search(user_question)
        st.write(match)

        # define the LLM
        llm = ChatOpenAI(
            openai_api_key = OPENAI_API_KEY,
            temperature = 0,
            max_tokens = 1000,
            model = "gpt-3.5-turbo"
        )
        # output results
        chain = load_qa_chain(llm, chain_type="stuff")
        response = chain.run(question = user_question, input_documents=match)
        st.write(response)
