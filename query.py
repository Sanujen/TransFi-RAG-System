"""
query.py
========
Query flow for TransFi RAG System.

Usage:
  python query.py --question "What is BizPay?"
  python query.py --questions questions.txt --concurrent
"""

import argparse
import asyncio
import time
from utils.embedding import load_index, retrieve_similar_chunks
from utils.llm_utils import generate_answer
from utils.metrics import QueryMetrics

INDEX_DIR = "data/index"


async def process_question(question, index, metadatas, top_k=3):
    metrics = QueryMetrics()

    # Retrieval
    t0 = time.time()
    results = retrieve_similar_chunks(question, top_k, index, metadatas)
    metrics.retrieval_time = time.time() - t0
    metrics.docs_retrieved = len(results)

    # Prepare context (concatenate chunks)
    context = " ".join([f"[{r['source']}] " for r in results[:2]])
    metrics.docs_used = len(results[:2])

    # LLM Answer
    t1 = time.time()
    answer = await generate_answer(context, question)
    metrics.llm_time = time.time() - t1
    # get input and output tokens
    metrics.input_tokens = len(question.split())
    metrics.output_tokens = len(answer.split())
    # Output
    print(f"\nQuestion: {question}")
    print(f"Answer: {answer}\n")
    print("Sources:")
    for r in results[:2]:
        print(f"  - {r['source']} (Score: {r['score']:.3f})")

    metrics.print_summary()


async def main(args):
    index, metadatas = load_index(INDEX_DIR)

    if args.question:
        await process_question(args.question, index, metadatas)
    elif args.questions:
        with open(args.questions, "r", encoding="utf-8") as f:
            questions = [q.strip() for q in f.readlines() if q.strip()]

        if args.concurrent:
            await asyncio.gather(*(process_question(q, index, metadatas) for q in questions))
        else:
            for q in questions:
                await process_question(q, index, metadatas)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Async RAG Query Engine for TransFi")
    parser.add_argument("--question", type=str, help="Single question string")
    parser.add_argument("--questions", type=str, help="File containing list of questions")
    parser.add_argument("--concurrent", action="store_true", help="Enable concurrent queries")
    args = parser.parse_args()

    asyncio.run(main(args))
