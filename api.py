"""
api.py
======
FastAPI wrapper around the TransFi RAG pipeline.

Run:
    uvicorn api:app --port 8000
"""

import asyncio
import httpx
import time
from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import List, Optional

from ingest import main as run_ingestion           
from utils.embedding import load_index, retrieve_similar_chunks
from utils.llm_utils import generate_answer
from utils.metrics import QueryMetrics

INDEX_DIR = "data/index"

app = FastAPI(title="TransFi RAG API", version="1.0")


# -----------------------------
# Pydantic Schemas
# -----------------------------
class IngestRequest(BaseModel):
    urls: List[HttpUrl]
    callback_url: Optional[HttpUrl] = None


class QueryRequest(BaseModel):
    question: str


class BatchQueryRequest(BaseModel):
    questions: List[str]
    callback_url: Optional[HttpUrl] = None


# -----------------------------
# Helper: Webhook Sender
# -----------------------------
async def send_webhook(callback_url, payload: dict):
    """POST metrics to the callback webhook endpoint."""
    # Ensure URL is string
    callback_url = str(callback_url)

    # Convert all HttpUrl and non-serializable objects to str
    def make_json_safe(obj):
        if isinstance(obj, dict):
            return {k: make_json_safe(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [make_json_safe(v) for v in obj]
        elif "HttpUrl" in str(type(obj)):
            return str(obj)
        else:
            return obj

    safe_payload = make_json_safe(payload)

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(callback_url, json=safe_payload, timeout=15)
            print(f"[WEBHOOK] Sent → {callback_url} | Status {resp.status_code}")
        except Exception as e:
            print(f"[WEBHOOK ERROR] {e}")


# -----------------------------
# Background Ingestion Task
# -----------------------------
async def background_ingest(urls: List[str], callback_url: Optional[str]):
    start = time.time()
    try:
        await run_ingestion(urls[0])
        metrics = {
            "status": "completed",
            "total_time": round(time.time() - start, 2),
            "urls": urls
        }
    except Exception as e:
        metrics = {"status": "failed", "error": str(e)}

    if callback_url:
        await send_webhook(callback_url, {"metrics": metrics})
    else:
        print("[INFO] Ingestion completed (no webhook)")


# -----------------------------
# Background Query Task
# -----------------------------
async def process_question(question: str, index, metadatas, top_k=3):
    metrics = QueryMetrics()

    # Retrieval
    t0 = time.time()
    results = retrieve_similar_chunks(question, top_k, index, metadatas)
    metrics.retrieval_time = time.time() - t0
    metrics.docs_retrieved = len(results)

    # Context
    context = " ".join([f"[{r['source']}]" for r in results[:2]])
    metrics.docs_used = len(results[:2])

    # LLM Answer
    t1 = time.time()
    answer = await generate_answer(context, question)
    metrics.llm_time = time.time() - t1

    return {
        "question": question,
        "answer": answer,
        "sources": [r["source"] for r in results[:2]],
        "metrics": metrics,
    }


# -----------------------------
# API Endpoints
# -----------------------------
@app.post("/api/ingest")
async def ingest_endpoint(req: IngestRequest, background_tasks: BackgroundTasks):
    """Trigger ingestion asynchronously."""
    background_tasks.add_task(background_ingest, req.urls, req.callback_url)
    return {"message": "Ingestion started", "urls": req.urls}


@app.post("/api/query")
async def query_endpoint(req: QueryRequest):
    """Handle single question query."""
    try:
        index, metadatas = load_index(INDEX_DIR)
        result = await process_question(req.question, index, metadatas)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/query/batch")
async def batch_query_endpoint(req: BatchQueryRequest, background_tasks: BackgroundTasks):
    """Handle multiple questions concurrently; supports webhook callback."""
    try:
        index, metadatas = load_index(INDEX_DIR)

        async def process_all():
            results = await asyncio.gather(
                *(process_question(q, index, metadatas) for q in req.questions)
            )
            return {"results": results, "count": len(results)}

        out = await process_all()  # run queries

        if req.callback_url:
            background_tasks.add_task(send_webhook, req.callback_url, out)

        return out  # always return results to client


    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))