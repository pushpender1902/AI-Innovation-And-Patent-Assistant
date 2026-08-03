from services.vector_store import search as chroma_search, count


def search_real_patents(query, limit=2):
    """
    Semantic patent search using the local ChromaDB corpus.

    Returns only real USPTO patents that contain a patent_id.
    Falls back to [] if the corpus is empty.
    """

    if count() == 0:
        return []

    try:
        try:
            results = chroma_search(
                query,
                n_results=limit * 2,
                where={"source": "USPTO"},
            )
        except Exception:
            # Older ingested data may not have source metadata
            results = chroma_search(
                query,
                n_results=limit * 2,
            )

        patents = []

        for r in results:

            meta = r.get("metadata", {})

            patent_id = meta.get("patent_id", "").strip()

            if not patent_id:
                continue

            patents.append(
                {
                    "patent_id": patent_id,
                    "title": meta.get("title", ""),
                    "year": meta.get("year", ""),
                    "abstract": r.get("text", "")[:350].strip(),
                    "url": f"https://patents.google.com/patent/{patent_id}",
                    "source": meta.get("source", "USPTO"),
                    "score": round(r.get("score", 0), 4),
                }
            )

        # Highest similarity first
        patents.sort(
            key=lambda x: x["score"],
            reverse=True,
        )

        return patents[:limit]

    except Exception as e:
        print(f"[PatentService] {e}")
        return []