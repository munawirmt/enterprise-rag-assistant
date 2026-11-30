# 🏢 Enterprise Knowledge Assistant (Multi-Format RAG Chatbot with RBAC)

### 🔴 Live Demo: [Click here to try the Enterprise AI Assistant](https://enterprise-rag-assistant-ye7u6dntowxnsx2vc3ptrc.streamlit.app/)
*(Demo HR Manager Password: `admin123`)*

An enterprise-grade Retrieval-Augmented Generation (RAG) chatbot built with **Python, LangChain, Google Gemini API, ChromaDB, and Streamlit**. Designed to securely query internal company policies across multiple document formats with Role-Based Access Control (RBAC).

## 🚀 Key Enterprise Features
* **Role-Based Access Control (RBAC):** Metadata-level security filtering ensures `Employees` only access public policies, while `HR Managers` can upload and query confidential documents.
* **Multi-Format Document Ingestion:** Supports `.pdf`, `.docx` (Word), and `.xlsx` (Excel) files simultaneously.
* **Conversational Memory:** Context-aware history retriever allows natural, multi-turn follow-up questions.
* **Resilient LLM Architecture:** Auto-discovers available Gemini models with built-in retry and fallback mechanisms to handle API rate limits and 503 server spikes.
* **Persistent Vector Storage:** Uses local disk-persisted `ChromaDB` for fast retrieval across sessions.
* **Automated Quality Evaluation (`evaluate.py`):** Implements an *LLM-as-a-Judge* pipeline to score responses on Faithfulness (zero-hallucination) and Relevance.
* **Containerized Deployment:** Includes a production-ready `Dockerfile`.

## 🛠️ Tech Stack
* **Frontend:** Streamlit
* **Orchestration:** LangChain (`langchain-classic`, `langchain-chroma`, `langchain-google-genai`)
* **LLM & Embeddings:** Google Gemini (`gemini-3.5-flash-lite` / `gemini-3.8-flash` & `gemini-embedding-001`)
* **Vector Database:** ChromaDB
* **Deployment:** Docker

## ⚙️ Local Setup & Installation
1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd enterprise-rag-assistant
   ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Set up environment variables:**
   Create a `.env` file in the root directory and add your Gemini API key:
   ```env
   GOOGLE_API_KEY="your_api_key_here"
   ```
4. **Run the application:**
   ```bash
   streamlit run app.py
   ```
5. **Run Accuracy Evaluation:**
   ```bash
   python evaluate.py
   ```
