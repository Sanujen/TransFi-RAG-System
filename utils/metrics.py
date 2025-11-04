import time

class MetricsLogger:
    def __init__(self):
        self.start_time = time.time()
        self.pages_scraped = 0
        self.pages_failed = 0
        self.total_chunks = 0
        self.total_tokens = 0
        self.errors = []
        self.indexing_time = 0.0

    def summary(self):
        total_time = time.time() - self.start_time
        avg_scrape = total_time / (self.pages_scraped or 1)
        return {
            "Total Time (s)": round(total_time, 2),
            "Pages Scraped": self.pages_scraped,
            "Pages Failed": self.pages_failed,
            "Total Chunks Created": self.total_chunks,
            "Total Tokens Processed": self.total_tokens,
            "Indexing Time (s)": round(self.indexing_time, 2),
            "Average Scraping Time per Page (s)": round(avg_scrape, 2),
            "Errors": self.errors or ["None"]
        }

    def print_summary(self):
        print("\n=== Ingestion Metrics ===")
        for k, v in self.summary().items():
            print(f"{k}: {v}")

class QueryMetrics:
    def __init__(self):
        self.start_time = time.time()
        self.retrieval_time = 0.0
        self.llm_time = 0.0
        self.postproc_time = 0.0
        self.docs_retrieved = 0
        self.docs_used = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def summary(self):
        total_time = time.time() - self.start_time
        estimated_cost = (self.input_tokens + self.output_tokens) * 0.0002
        return {
            "Total Latency (s)": round(total_time, 2),
            "Retrieval Time (s)": round(self.retrieval_time, 2),
            "LLM Time (s)": round(self.llm_time, 2),
            "Post-processing Time (s)": round(self.postproc_time, 2),
            "Documents Retrieved": self.docs_retrieved,
            "Documents Used in Answer": self.docs_used,
            "Input Tokens": self.input_tokens,
            "Output Tokens": self.output_tokens,
            "Estimated Cost": "$"+str(estimated_cost)
        }

    def print_summary(self):
        print("\n=== Query Metrics ===")
        for k, v in self.summary().items():
            print(f"{k}: {v}")