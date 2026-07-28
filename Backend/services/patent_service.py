from services.vector_store import search as chroma_search, count


def search_real_patents(query, limit=5):
    """
    Semantic patent search via local ChromaDB corpus.
    Returns real USPTO patents that were ingested via the pipeline.
    Falls back to [] if the patent corpus hasn't been ingested yet.
    """
    if count() == 0:
        return []

    try:
        # Try filtered search for USPTO patents first (requires re-ingestion with new metadata)
        try:
            results = chroma_search(query, n_results=limit * 2, where={"source": "USPTO"})
        except Exception:
            # where filter throws if no documents match that filter — fall back to unfiltered
            results = chroma_search(query, n_results=limit * 2)

        patents = []
        for r in results:
            meta = r.get("metadata", {})
            patent_id = meta.get("patent_id", "")
            title = meta.get("title", "")
            # Only return entries that have a real patent_id stored in metadata
            if not patent_id:
                continue
            patents.append({
                "patent_id": patent_id,
                "title": title,
                "year": meta.get("year", ""),
                "abstract": r.get("text", "")[:400].strip(),
                "url": f"https://patents.google.com/patent/{patent_id}",
                "source": "USPTO",
                "score": r.get("score", 0),
            })
        return patents[:limit]
    except Exception as e:
        print(f"Patent ChromaDB search error: {e}")
        return []
