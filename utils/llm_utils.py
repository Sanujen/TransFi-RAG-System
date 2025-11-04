import os
import asyncio
from typing import List
from transformers import pipeline

# lightweight model
qa_pipeline = pipeline(
    "text-generation",
    model="gpt2",
    max_new_tokens=150,
    do_sample=True,
    temperature=0.2
)

async def generate_answer(context: str, question: str) -> str:
    """Generate an answer asynchronously."""
    loop = asyncio.get_event_loop()
    prompt = f"Context: {context}\nQuestion: {question}\nAnswer:"
    result = await loop.run_in_executor(None, qa_pipeline, prompt)
    return result[0]['generated_text'].split("Answer:")[-1].strip()
