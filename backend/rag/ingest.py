import os
import glob
import re
import yaml
import pickle
import asyncio
from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
from backend.database import AsyncSessionLocal, init_db
from backend.models import TranscriptChunkModel

TRANSCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "temp_transcripts", "episodes"))
INDEX_CACHE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "index_cache.pkl"))

def parse_transcript_file(file_path: str) -> Dict[str, Any]:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    # Extract YAML frontmatter
    meta = {}
    content = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
            except Exception:
                meta = {}
            content = parts[2]

    guest = meta.get("guest") or os.path.basename(os.path.dirname(file_path)).replace("-", " ").title()
    title = meta.get("title") or guest
    publish_date = str(meta.get("publish_date", ""))
    slug = os.path.basename(os.path.dirname(file_path))

    return {
        "guest": guest,
        "title": title,
        "publish_date": publish_date,
        "slug": slug,
        "content": content
    }

def chunk_content(content: str, target_words: int = 350) -> List[str]:
    # Split content into paragraphs or speaker turns
    raw_blocks = re.split(r'\n\s*\n', content)
    chunks = []
    current_chunk = []
    current_word_count = 0

    for block in raw_blocks:
        clean_block = block.strip()
        if not clean_block:
            continue
        words = clean_block.split()
        if current_word_count + len(words) > target_words and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = [clean_block]
            current_word_count = len(words)
        else:
            current_chunk.append(clean_block)
            current_word_count += len(words)

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks

async def run_ingestion(limit_episodes: int = None) -> Dict[str, Any]:
    print(f"[Ingest] Scanning transcript directory: {TRANSCRIPTS_DIR}")
    await init_db()

    if not os.path.exists(TRANSCRIPTS_DIR):
        print(f"[Ingest] Warning: Directory {TRANSCRIPTS_DIR} not found.")
        return {"status": "error", "message": f"Directory {TRANSCRIPTS_DIR} not found."}

    pattern = os.path.join(TRANSCRIPTS_DIR, "*", "transcript.md")
    files = glob.glob(pattern)
    if limit_episodes and limit_episodes > 0:
        files = files[:limit_episodes]

    print(f"[Ingest] Found {len(files)} transcript files to process.")

    chunks_data = []

    async with AsyncSessionLocal() as session:
        # Clear existing transcript chunks to avoid duplicates
        from sqlalchemy import delete
        await session.execute(delete(TranscriptChunkModel))

        total_chunks = 0
        for idx, file_path in enumerate(files):
            parsed = parse_transcript_file(file_path)
            raw_chunks = chunk_content(parsed["content"])

            for c_idx, chunk_text in enumerate(raw_chunks):
                if len(chunk_text.strip()) < 50:
                    continue

                chunk_obj = TranscriptChunkModel(
                    guest=parsed["guest"],
                    title=parsed["title"],
                    publish_date=parsed["publish_date"],
                    episode_slug=parsed["slug"],
                    chunk_index=c_idx,
                    content=chunk_text
                )
                session.add(chunk_obj)
                chunks_data.append({
                    "id": chunk_obj.id,
                    "guest": parsed["guest"],
                    "title": parsed["title"],
                    "publish_date": parsed["publish_date"],
                    "slug": parsed["slug"],
                    "content": chunk_text
                })
                total_chunks += 1

            if (idx + 1) % 25 == 0 or idx == len(files) - 1:
                await session.commit()
                print(f"[Ingest] Processed {idx + 1}/{len(files)} episodes ({total_chunks} chunks)...")

    # Build TF-IDF Vectorizer index for search
    print("[Ingest] Building TF-IDF Hybrid Search Index...")
    corpus = [c["content"] for c in chunks_data]

    if corpus:
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=50000, stop_words="english")
        tfidf_matrix = vectorizer.fit_transform(corpus)

        index_payload = {
            "chunks": chunks_data,
            "vectorizer": vectorizer,
            "tfidf_matrix": tfidf_matrix
        }

        with open(INDEX_CACHE_PATH, "wb") as f:
            pickle.dump(index_payload, f)
        print(f"[Ingest] Saved search index to {INDEX_CACHE_PATH} ({len(chunks_data)} total chunks).")

    return {
        "status": "success",
        "episodes_processed": len(files),
        "total_chunks": len(chunks_data)
    }

if __name__ == "__main__":
    asyncio.run(run_ingestion())
