import asyncio
import json
from pathlib import Path
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import AnswerRelevancy, Faithfulness
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings

from app.core.config import get_settings
from app.retrieval.rag_chain import run_rag
from app.retrieval.vector_store import hybrid_search
from app.retrieval.reranker import rerank_documents

settings = get_settings()
DATASET_PATH = Path(__file__).resolve().parent / "eval_dataset.json"

with open(DATASET_PATH, "r", encoding="utf-8") as f:
    samples = json.load(f)


async def main():
    rows = []
    for sample in samples:
        q = sample["question"]
        answer, _ = await run_rag(q, stream=False)

        candidates = hybrid_search(q, top_k=20)
        top_docs = rerank_documents(q, candidates, top_n=5)
        contexts = [d["text"] for d in top_docs]

        rows.append(
            {
                "question": q,
                "answer": answer,
                "contexts": contexts,
                "ground_truth": sample.get("ground_truth", ""),
            }
        )

    dataset = Dataset.from_list(rows)

    judge_llm = LangchainLLMWrapper(
        ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite",
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.0,
        )
    )
    judge_embeddings = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5")
    )

    metrics = [
        AnswerRelevancy(llm=judge_llm, embeddings=judge_embeddings),
        Faithfulness(llm=judge_llm),
    ]

    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=judge_llm,
        embeddings=judge_embeddings,
    )
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
