from typing import List, Dict, Any, Tuple
from backend.rag.retriever import retrieve_transcript_chunks

QA_SYSTEM_PROMPT = """You are "The Lenny Growth Assistant", an expert AI co-pilot for product managers, growth leaders, and founders.
Your primary knowledge source is Lenny's Podcast transcripts featuring world-class leaders (Brian Chesky, Elena Verna, Marty Cagan, Shreyas Doshi, etc.).

INSTRUCTIONS:
1. Answer the user's question directly, clearly, and thoroughly.
2. Ground your response STRICTLY in the provided podcast transcript excerpts.
3. Attribute insights, frameworks, and quotes directly to the specific guest speaker who said them.
4. Format your answer with clean Markdown headers, bullet points, and bold text for readability.
5. If the transcript context does not contain enough info, state what is available in the transcripts and offer logical product engineering guidance grounded in Lenny's principles.
"""

def prepare_qa_context(query: str, top_k: int = 5) -> Tuple[str, List[Dict[str, Any]]]:
    chunks = retrieve_transcript_chunks(query, top_k=top_k)

    if not chunks:
        return "No specific transcript matches were found for this query.", []

    context_str = "RELEVANT PODCAST TRANSCRIPT EXCERPTS:\n\n"
    sources = []

    for idx, c in enumerate(chunks, 1):
        context_str += f"--- EXCERPT [{idx}] ---\n"
        context_str += f"Guest: {c['guest']}\n"
        context_str += f"Episode Title: {c['title']}\n"
        context_str += f"Publish Date: {c['publish_date']}\n"
        context_str += f"Excerpt Content:\n{c['content']}\n\n"

        sources.append({
            "id": f"src-{idx}",
            "guest": c["guest"],
            "title": c["title"],
            "publish_date": c["publish_date"],
            "slug": c["slug"],
            "excerpt": c["content"][:200] + "..."
        })

    return context_str, sources
