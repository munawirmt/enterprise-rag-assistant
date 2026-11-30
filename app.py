import streamlit as st
import os
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_community.vectorstores import Chroma
from langchain_classic.chains import create_history_aware_retriever, create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

st.set_page_config(page_title="Munu Enterprise AI", page_icon="🏢", layout="wide")

# --- 1. ROLE-BASED SECURITY & LOGIN ---
if "user_role" not in st.session_state:
    st.session_state.user_role = None

if not st.session_state.user_role:
    st.title("🏢 Enterprise Knowledge Portal - Login")
    st.write("തുടരുന്നതിനായി നിങ്ങളുടെ റോൾ തിരഞ്ഞെടുക്കുക (Role-Based Access Control):")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("👤 Login as Employee (പൊതുവായ വിവരങ്ങൾ മാത്രം)", use_container_width=True):
            st.session_state.user_role = "employee"
            st.rerun()
    with col2:
        password = st.text_input("HR Manager Password (നൽകുക: admin123)", type="password")
        if st.button("🔐 Login as HR Manager (എല്ലാ ഫയലുകളും)", use_container_width=True):
            if password == "admin123":
                st.session_state.user_role = "manager"
                st.rerun()
            else:
                st.error("തെറ്റായ പാസ്‌വേഡ്!")
    st.stop()

# --- 2. AUTO-DETECT LLM WITH FALLBACK ---
@st.cache_resource
def get_working_llm():
    preferred_models = ["gemini-3.5-flash-lite", "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash"]
    available_models = []
    try:
        genai.configure(api_key=api_key)
        for m in genai.list_models():
            if "generateContent" in m.supported_generation_methods:
                available_models.append(m.name.replace("models/", ""))
    except Exception:
        available_models = preferred_models

    valid_models = [m for m in preferred_models if m in available_models] or preferred_models
    llm_list = [ChatGoogleGenerativeAI(model=m, temperature=0.2).with_retry(stop_after_attempt=2) for m in valid_models[:3]]
    return llm_list[0].with_fallbacks(llm_list[1:]) if len(llm_list) > 1 else llm_list[0]

# --- 3. PERSISTENT VECTOR DB (ChromaDB on Disk) ---
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
PERSIST_DIR = "./enterprise_chroma_db"
vectorstore = Chroma(persist_directory=PERSIST_DIR, embedding_function=embeddings)

# --- 4. MULTI-FORMAT FILE PROCESSOR ---
def process_and_store_files(uploaded_files, access_level):
    all_docs = []
    for file in uploaded_files:
        temp_path = f"temp_{file.name}"
        with open(temp_path, "wb") as f:
            f.write(file.getbuffer())
        
        docs = []
        if file.name.endswith(".pdf"):
            docs = PyPDFLoader(temp_path).load()
        elif file.name.endswith(".docx"):
            docs = Docx2txtLoader(temp_path).load()
        elif file.name.endswith(".xlsx"):
            df = pd.read_excel(temp_path)
            text = df.to_string(index=False)
            docs = [Document(page_content=text, metadata={"source": file.name, "page": 0})]
        
        # ഓരോ ഡോക്യുമെന്റിലും Security Access Level ടാഗ് ചെയ്യുന്നു
        for d in docs:
            d.metadata["access_level"] = access_level
            d.metadata["source_file"] = file.name
        all_docs.extend(docs)
        os.remove(temp_path)

    if all_docs:
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        splits = splitter.split_documents(all_docs)
        vectorstore.add_documents(splits)

# --- SIDEBAR: DOCUMENT MANAGEMENT ---
with st.sidebar:
    st.success(f"Logged in as: **{st.session_state.user_role.upper()}**")
    if st.button("Logout"):
        st.session_state.user_role = None
        st.session_state.chat_history = []
        st.rerun()
    
    st.divider()
    st.header("📂 Knowledge Base Upload")
    uploaded_files = st.file_uploader(
        "PDF, Word (.docx), Excel (.xlsx) ഫയലുകൾ തിരഞ്ഞെടുക്കുക", 
        type=["pdf", "docx", "xlsx"], 
        accept_multiple_files=True
    )
    
    # മാനേജർമാർക്ക് മാത്രം Confidential ഫയലുകൾ അപ്‌ലോഡ് ചെയ്യാം
    access_tag = "public"
    if st.session_state.user_role == "manager":
        access_tag = st.selectbox("Document Security Level:", ["public", "confidential"])
    
    if st.button("Save to Database") and uploaded_files:
        with st.spinner("ഡാറ്റാബേസിലേക്ക് സേവ് ചെയ്യുന്നു..."):
            process_and_store_files(uploaded_files, access_tag)
            st.success(f"{len(uploaded_files)} ഫയലുകൾ സ്ഥിരമായി സേവ് ചെയ്തു!")

# --- 5. CONVERSATIONAL RAG CHAIN WITH SECURITY FILTER ---
st.title("🤖 Enterprise Knowledge Assistant")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# Role-based Metadata Filter: Employee-ക്ക് 'public' ഫയലുകൾ മാത്രമേ തിരയാൻ കഴിയൂ
search_filter = {"access_level": "public"} if st.session_state.user_role == "employee" else None
retriever = vectorstore.as_retriever(search_kwargs={"k": 4, "filter": search_filter})
llm = get_working_llm()

# പഴയ ചാറ്റ് ഓർത്തുവെച്ച് പുതിയ ചോദ്യത്തെ മാറ്റിയെടുക്കുന്ന Prompt
contextualize_q_prompt = ChatPromptTemplate.from_messages([
    ("system", "Given a chat history and the latest user question, formulate a standalone question. Do NOT answer it, just reformulate it if needed."),
    MessagesPlaceholder("chat_history"),
    ("human", "{input}"),
])
history_aware_retriever = create_history_aware_retriever(llm, retriever, contextualize_q_prompt)

# ഉത്തരം നൽകുന്ന Prompt
qa_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an Enterprise AI Assistant. Use the context below to answer accurately. If the answer is not in the context (or restricted due to access rights), say 'നിങ്ങൾക്ക് ലഭ്യമായ ഡോക്യുമെന്റുകളിൽ ഈ വിവരമില്ല.'\n\nContext: {context}"),
    MessagesPlaceholder("chat_history"),
    ("human", "{input}"),
])
qa_chain = create_stuff_documents_chain(llm, qa_prompt)
rag_chain = create_retrieval_chain(history_aware_retriever, qa_chain)

# പഴയ ചാറ്റുകൾ സ്ക്രീനിൽ കാണിക്കുന്നു
for message in st.session_state.chat_history:
    role = "user" if isinstance(message, HumanMessage) else "assistant"
    with st.chat_message(role):
        st.markdown(message.content)

# പുതിയ ചോദ്യം സ്വീകരിക്കുന്നു (ChatGPT Style Input)
if user_input := st.chat_input("നിങ്ങളുടെ ചോദ്യം ഇവിടെ ചോദിക്കൂ..."):
    with st.chat_message("user"):
        st.markdown(user_input)
    
    with st.chat_message("assistant"):
        with st.spinner("ചിന്തിക്കുന്നു..."):
            response = rag_chain.invoke({"input": user_input, "chat_history": st.session_state.chat_history})
            answer = response["answer"]
            st.markdown(answer)
            
            with st.expander("അവലംബം (Sources & Security Tag)"):
                for doc in response["context"]:
                    src = doc.metadata.get("source_file", "Unknown")
                    lvl = doc.metadata.get("access_level", "public").upper()
                    st.write(f"- **{src}** `[{lvl}]`: {doc.page_content[:120]}...")

    # ചാറ്റ് ഹിസ്റ്ററിയിലേക്ക് സേവ് ചെയ്യുന്നു
    st.session_state.chat_history.extend([HumanMessage(content=user_input), AIMessage(content=answer)])
