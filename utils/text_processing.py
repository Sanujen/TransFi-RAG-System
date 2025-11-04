import re
from bs4 import BeautifulSoup
import os

def clean_html(html: str) -> str:
    """Remove scripts, styles, and unnecessary whitespace from HTML."""
    soup = BeautifulSoup(html, "lxml")
    for script in soup(["script", "style", "noscript"]):
        script.extract()
    text = re.sub(r"\s+", " ", soup.get_text(separator=" ", strip=True))
    return text


def chunk_text(text: str, max_len: int = 500, overlap: int = 50):
    """
    Split text into chunks for embeddings.
    
    Args:
        text (str): Input text.
        max_len (int): Approximate max length per chunk (tokens/words).
        overlap (int): Number of words to overlap between chunks.
    
    Returns:
        List[str]: List of text chunks.
    """
    # Split into sentences using regex for ., !, ?
    sentences = re.split(r'(?<=[.!?]) +', text)
    
    chunks = []
    current = []
    current_len = 0
    
    for s in sentences:
        words = s.split()
        if current_len + len(words) > max_len:
            # Save chunk
            chunks.append(" ".join(current))
            # Start new chunk with overlap
            current = current[-overlap:] if overlap < len(current) else current
            current_len = len(current)
        current.extend(words)
        current_len += len(words)
    
    if current:
        chunks.append(" ".join(current))
    
    return chunks


def save_text(path, slug, content):
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, f"{slug}.txt"), "w", encoding="utf-8") as f:
        f.write(content)
