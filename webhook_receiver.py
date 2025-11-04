"""
webhook_receiver.py
===================
Simple listener for webhook callbacks from TransFi RAG API.
Run:
    python webhook_receiver.py --port 8001
"""

import argparse
from datetime import datetime
from fastapi import FastAPI, Request
import uvicorn

app = FastAPI()

@app.post("/webhook")
async def receive_webhook(request: Request):
    payload = await request.json()
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[{ts}] Received webhook payload:\n{payload}\n")
    return {"status": "received"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    uvicorn.run(app, host="0.0.0.0", port=args.port)
