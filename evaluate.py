import os
import google.generativeai as genai
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

print("1. Loading Vector Database...")
embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
vectorstore = Chroma(persist_directory="./enterprise_chroma_db", embedding_function=embeddings)
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})

# തിരക്ക് കുറഞ്ഞ മോഡൽ തനിയെ കണ്ടെത്തുന്നു
def get_fast_judge():
    preferred = ["gemini-3.5-flash-lite", "gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash"]
    genai.configure(api_key=api_key)
    available = [m.name.replace("models/", "") for m in genai.list_models() if "generateContent" in m.supported_generation_methods]
    chosen = next((m for m in preferred if m in available), available[0])
    print(f"2. Using Judge Model: {chosen}")
    return ChatGoogleGenerativeAI(model=chosen, temperature=0, max_retries=1)

judge_llm = get_fast_judge()

def evaluate_rag(question, generated_answer):
    print("3. Fetching documents from database...")
    docs = retriever.invoke(question)
    context_text = "\n\n".join([d.page_content for d in docs])

    eval_prompt = f"""
    You are an Enterprise AI Quality Auditor. Evaluate the AI's answer based ONLY on the retrieved context.
    
    Question: {question}
    Retrieved Context: {context_text}
    AI Generated Answer: {generated_answer}
    
    Score the following from 1 to 10 (10 being best):
    1. Faithfulness (Is the answer 100% supported by the context without any made-up facts?)
    2. Relevance (Does the answer directly address the user's question?)
    
    Return ONLY a valid JSON object like this:
    {{"faithfulness": 9, "relevance": 10, "reason": "Short explanation"}}
    """
    
    print("4. Evaluating accuracy with AI...")
    result = judge_llm.invoke(eval_prompt)
    return result.content

if __name__ == "__main__":
    sample_q = "How many days of WFH are allowed?"
    sample_ans = "Employees can take 2 days of Work From Home per week with manager approval."
    
    report = evaluate_rag(sample_q, sample_ans)
    print("\n--- EVALUATION REPORT ---")
    print(report)
