import os
import logging
import chromadb

from services.llm_service import embed, embed_batch

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_client = None
_collection = None


def _get_collection():
    global _client, _collection

    if _collection is not None:
        return _collection

    db_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "chroma_db",
    )

    _client = chromadb.PersistentClient(path=db_path)

    _collection = _client.get_or_create_collection(
        name="patents",
        metadata={
            "hnsw:space": "cosine",
        },
    )

    logger.info("Connected to ChromaDB")

    return _collection


# ============================================================
# Add Documents
# ============================================================

def add_documents(docs, ids, metadatas=None):

    if not docs:
        return

    col = _get_collection()

    existing_ids = set(col.get(include=[])["ids"])

    new_docs = []
    new_ids = []
    new_meta = []

    for i, doc_id in enumerate(ids):

        if doc_id in existing_ids:
            continue

        new_docs.append(docs[i])
        new_ids.append(doc_id)

        if metadatas:
            new_meta.append(metadatas[i])
        else:
            new_meta.append({})

    if not new_docs:

        logger.info("No new documents to insert.")

        return

    embeddings = embed_batch(new_docs)

    col.add(
        embeddings=embeddings,
        documents=new_docs,
        ids=new_ids,
        metadatas=new_meta,
    )

    logger.info(f"Inserted {len(new_docs)} documents.")


# ============================================================
# Search
# ============================================================

def search(query, n_results=5, where=None):

    col = _get_collection()

    total = col.count()

    if total == 0:
        return []

    kwargs = {

        "query_embeddings": [

            embed(query)

        ],

        "n_results": min(

            n_results,

            total,

        )

    }

    if where:

        kwargs["where"] = where

    try:

        results = col.query(**kwargs)

    except Exception as e:

        logger.error(f"Chroma search failed: {e}")

        return []

    docs = results["documents"][0]

    distances = results["distances"][0]

    metadatas = results.get(
        "metadatas",
        [[]],
    )[0]

    output = []

    for doc, dist, meta in zip(

        docs,

        distances,

        metadatas,

    ):

        output.append(

            {

                "text": doc,

                "score": round(

                    1 - dist,

                    3,

                ),

                "metadata": meta,

            }

        )

    return output


# ============================================================
# Count
# ============================================================

def count():

    return _get_collection().count()


# ============================================================
# Existing IDs
# ============================================================

def get_existing_ids():

    return set(

        _get_collection().get(

            include=[]

        )["ids"]

    )