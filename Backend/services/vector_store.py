import os
import chromadb
from services.llm_service import embed, embed_batch

_collection = None


def _get_collection():
    global _collection
    if _collection is None:
        db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")
        client = chromadb.PersistentClient(path=db_path)
        _collection = client.get_or_create_collection(
            "patents",
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def add_documents(docs, ids, metadatas=None):
    col = _get_collection()
    embeddings = embed_batch(docs)   # single API call for all docs
    col.add(
        embeddings=embeddings,
        documents=docs,
        ids=ids,
        metadatas=metadatas or [{} for _ in docs],
    )


def search(query, n_results=5, where=None):
    col = _get_collection()
    total = col.count()
    if total == 0:
        return []
    kwargs = {
        "query_embeddings": [embed(query)],
        "n_results": min(n_results, total),
    }
    if where:
        kwargs["where"] = where
    results = col.query(**kwargs)
    docs = results["documents"][0]
    distances = results["distances"][0]
    metadatas = results.get("metadatas", [[]])[0]
    return [
        {"text": doc, "score": round(1 - dist, 3), "metadata": meta}
        for doc, dist, meta in zip(docs, distances, metadatas)
    ]


def count():
    return _get_collection().count()


def get_existing_ids():
    """Return set of all document IDs already in the collection. Fast — no embeddings loaded."""
    return set(_get_collection().get(include=[])["ids"])
