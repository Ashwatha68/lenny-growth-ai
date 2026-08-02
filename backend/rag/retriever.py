import os
import pickle
import numpy as np
from typing import List, Dict, Any
from sklearn.metrics.pairwise import cosine_similarity

INDEX_CACHE_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "index_cache.pkl"))

_search_cache = None

def load_search_index():
    global _search_cache
    if _search_cache is not None:
        return _search_cache

    if os.path.exists(INDEX_CACHE_PATH):
        try:
            with open(INDEX_CACHE_PATH, "rb") as f:
                _search_cache = pickle.load(f)
                print(f"[Retriever] Loaded search index with {len(_search_cache['chunks'])} chunks.")
                return _search_cache
        except Exception as e:
            print(f"[Retriever] Error loading index cache: {e}")
    return None

def retrieve_transcript_chunks(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    index = load_search_index()
    if not index or not index.get("chunks"):
        print("[Retriever] Index cache empty or missing.")
        return []

    chunks = index["chunks"]
    vectorizer = index["vectorizer"]
    tfidf_matrix = index["tfidf_matrix"]

    try:
        query_vec = vectorizer.transform([query])
        scores = cosine_similarity(query_vec, tfidf_matrix).flatten()

        # Keyword boost for guest names or exact matches
        query_lower = query.lower()
        for idx, chunk in enumerate(chunks):
            guest_lower = chunk["guest"].lower()
            title_lower = chunk["title"].lower()
            if guest_lower in query_lower:
                scores[idx] += 0.35
            if title_lower in query_lower:
                scores[idx] += 0.20

        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            score = float(scores[idx])
            if score <= 0.001:
                continue
            item = chunks[idx]
            results.append({
                "id": item.get("id"),
                "guest": item.get("guest"),
                "title": item.get("title"),
                "publish_date": item.get("publish_date"),
                "slug": item.get("slug"),
                "content": item.get("content"),
                "score": round(score, 4)
            })

        return results
    except Exception as e:
        print(f"[Retriever] Error during retrieval: {e}")
        return []
