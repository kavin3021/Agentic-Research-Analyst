"""
RAG Evaluation using Ragas framework with Claude (no OpenAI needed).
Run from ara/ folder with venv active:
  python eval/evaluate.py
"""

import asyncio
import httpx
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_anthropic import ChatAnthropic
from langchain_community.embeddings import HuggingFaceEmbeddings
import pandas as pd
import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "../backend/.env"))

API_BASE = "http://localhost:8000"

EVAL_QUESTIONS = [
    {
        "question": "What documents have been uploaded to the system?",
        "ground_truth": "The system contains uploaded documents stored in ChromaDB vector database."
    },
    {
        "question": "Search for information about market data in the database",
        "ground_truth": "The database contains market_data table with company revenue and growth metrics."
    },
    {
        "question": "What is the latest news about artificial intelligence?",
        "ground_truth": "Current AI developments including LLMs, agentic systems, and multimodal models."
    },
]


async def collect_responses():
    results = []
    async with httpx.AsyncClient(timeout=60.0) as client:
        for item in EVAL_QUESTIONS:
            print(f"\n📊 Evaluating: {item['question'][:60]}...")
            try:
                resp = await client.post(
                    f"{API_BASE}/api/chat",
                    json={
                        "query": item["question"],
                        "session_id": "eval_session",
                        "enable_thinking": False,
                        "tools_enabled": ["rag", "web_search", "sql"]
                    }
                )
                data = resp.json()
                answer = data.get("answer", "")
                sources = data.get("sources", [])
                context = [s["content"] for s in sources] if sources else ["No context retrieved"]
                print(f"   ✅ Answer: {answer[:80]}...")
                results.append({
                    "question": item["question"],
                    "answer": answer if answer else "No answer returned",
                    "contexts": context,
                    "ground_truth": item["ground_truth"]
                })
            except Exception as e:
                print(f"   ❌ Error: {e}")
                results.append({
                    "question": item["question"],
                    "answer": f"Error: {e}",
                    "contexts": ["Error"],
                    "ground_truth": item["ground_truth"]
                })
    return results


async def run_evaluation():
    print("=" * 60)
    print("🧪 RAGAS Evaluation — Agentic Research Analyst")
    print("=" * 60)

    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key:
        print("❌ ANTHROPIC_API_KEY not found in backend/.env")
        return

    print("🔧 Using Claude for evaluation (no OpenAI needed)...")
    claude_llm = LangchainLLMWrapper(
        ChatAnthropic(
            model="claude-3-5-haiku-20241022",
            api_key=anthropic_key,
            max_tokens=1000
        )
    )
    hf_embeddings = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    )

    responses = await collect_responses()

    dataset = Dataset.from_dict({
        "question":     [r["question"] for r in responses],
        "answer":       [r["answer"] for r in responses],
        "contexts":     [r["contexts"] for r in responses],
        "ground_truth": [r["ground_truth"] for r in responses]
    })

    print("\n📈 Running Ragas metrics (using Claude + HuggingFace)...")
    try:
        results = evaluate(
            dataset=dataset,
            metrics=[faithfulness, answer_relevancy],
            llm=claude_llm,
            embeddings=hf_embeddings
        )

        df = results.to_pandas()
        print("\n" + "=" * 60)
        print("📊 EVALUATION RESULTS")
        print("=" * 60)
        print(df[["question", "faithfulness", "answer_relevancy"]].to_string())

        print("\n📊 AVERAGE SCORES:")
        for col in ["faithfulness", "answer_relevancy"]:
            score = df[col].mean()
            bar = "█" * int(score * 20)
            print(f"  {col:25s}: {score:.3f} |{bar}|")

        os.makedirs("eval", exist_ok=True)
        df.to_csv("eval/evaluation_results.csv", index=False)
        print("\n✅ Results saved to eval/evaluation_results.csv")

    except Exception as e:
        print(f"❌ Ragas evaluation error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(run_evaluation())