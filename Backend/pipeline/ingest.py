"""
Data ingestion pipeline.
Sources:
  1. HuggingFace `kaustav16/patent_abstract_uspto` — 9.36M real US patents,
     streamed sequentially. Resumable: already-indexed IDs are skipped so
     you can quit and restart without losing progress.
  2. Semantic Scholar API (research papers across 15 tech domains)
All embedded via Together.ai or local Ollama and stored in ChromaDB.
Yields progress dicts so callers (Flask route, CLI) can display live updates.
"""

import sys
import os
import time
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"), override=True)

from services.vector_store import add_documents, count, get_existing_ids

DOMAINS = [
    "artificial intelligence machine learning",
    "computer vision image recognition",
    "natural language processing transformers",
    "robotics autonomous systems",
    "Internet of Things smart sensors",
    "blockchain distributed systems",
    "quantum computing algorithms",
    "biotechnology gene editing CRISPR",
    "renewable energy solar storage",
    "autonomous vehicles self driving",
    "augmented reality mixed reality",
    "cybersecurity zero trust",
    "drug discovery protein folding",
    "smart manufacturing industry 4.0",
    "5G wireless communications",
]


def _fetch_semantic_scholar(query, limit=12):
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    params = {"query": query, "limit": limit, "fields": "title,abstract,year"}
    try:
        r = requests.get(url, params=params, timeout=15)
        if r.status_code == 200:
            return r.json().get("data", [])
    except Exception as e:
        print(f"  Semantic Scholar error for '{query}': {e}")
    return []


def _stream_uspto_patents(seen_ids):
    """
    Iterate all 9.36M USPTO patents.
    Uses streaming=False so HuggingFace downloads the parquet file to the local
    cache (~/.cache/huggingface) on first run; subsequent runs read from disk with
    no CDN stalls. Yields one record at a time so memory stays flat.
    Skips any doc_id already in seen_ids (resumability).
    """
    from datasets import load_dataset

    os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "300")
    print("Loading USPTO dataset (downloads to local cache on first run)...")
    ds = load_dataset("kaustav16/patent_abstract_uspto", split="train")
    for item in ds:
        patent_id = str(item.get("patent_id") or "").strip()
        abstract = (item.get("patent_abstract") or "").strip()
        if not patent_id or not abstract or len(abstract) < 80:
            continue
        doc_id = f"patent_US{patent_id}"
        if doc_id in seen_ids:
            continue
        title = abstract.split(".")[0].strip()[:200]
        yield {
            "doc_id": doc_id,
            "patent_id": f"US{patent_id}",
            "title": title,
            "abstract": abstract,
        }


def ingest(ss_per_domain=10):
    """
    Generator — yields progress dicts as work happens.
    Types: status | progress | phase | done | error
    """
    seen_ids = get_existing_ids()
    already_had = len(seen_ids)

    yield {
        "type": "status",
        "message": f"Corpus before ingestion: {already_had:,} documents"
        + (f" — resuming, skipping {already_had:,} already indexed." if already_had else ""),
        "total_corpus": already_had,
    }

    batch_size = 200
    total_added = 0

    # --- Source 1: Full USPTO patent dataset ---
    yield {"type": "phase", "message": "Loading USPTO patents into local cache..."}

    batch_docs, batch_ids, batch_metas = [], [], []
    try:
        for rec in _stream_uspto_patents(seen_ids):
            seen_ids.add(rec["doc_id"])
            text = f"{rec['title']}. {rec['abstract']}"
            batch_docs.append(text[:1000])
            batch_ids.append(rec["doc_id"])
            batch_metas.append({
                "patent_id": rec["patent_id"],
                "title": rec["title"],
                "source": "USPTO",
                "year": "",
            })
            if len(batch_docs) >= batch_size:
                t0 = time.time()
                try:
                    add_documents(batch_docs, batch_ids, batch_metas)
                    total_added += len(batch_docs)
                    elapsed = time.time() - t0
                    yield {
                        "type": "progress",
                        "phase": "patents",
                        "run_total": total_added,
                        "total_corpus": already_had + total_added,
                        "batch_secs": round(elapsed, 1),
                    }
                except Exception as e:
                    yield {"type": "error", "message": f"Batch error: {e}"}
                batch_docs, batch_ids, batch_metas = [], [], []

        if batch_docs:
            add_documents(batch_docs, batch_ids, batch_metas)
            total_added += len(batch_docs)
            yield {
                "type": "progress",
                "phase": "patents",
                "run_total": total_added,
                "total_corpus": already_had + total_added,
            }

    except Exception as e:
        yield {"type": "error", "message": f"Patent ingestion stopped: {e}"}

    yield {
        "type": "phase",
        "message": f"Patent phase done — {total_added:,} new patents. Fetching Semantic Scholar papers...",
    }

    # --- Source 2: Semantic Scholar research papers ---
    ss_docs, ss_ids, ss_metas = [], [], []
    for i, domain in enumerate(DOMAINS):
        papers = _fetch_semantic_scholar(domain, limit=ss_per_domain)
        new_in_domain = 0
        for paper in papers:
            abstract = (paper.get("abstract") or "").strip()
            title = (paper.get("title") or "").strip()
            paper_id = paper.get("paperId", "")
            if not abstract or len(abstract) < 60 or not paper_id:
                continue
            doc_id = f"ss_{paper_id[:24]}"
            if doc_id in seen_ids:
                continue
            seen_ids.add(doc_id)
            new_in_domain += 1
            ss_docs.append(f"{title}. {abstract}"[:1000])
            ss_ids.append(doc_id)
            ss_metas.append({
                "title": title[:200],
                "year": str(paper.get("year", "")),
                "domain": domain,
                "source": "semantic_scholar",
            })

        yield {
            "type": "progress",
            "phase": "semantic_scholar",
            "domain": domain,
            "step": i + 1,
            "total_steps": len(DOMAINS),
            "new_papers": new_in_domain,
        }
        time.sleep(0.4)

    for i in range(0, len(ss_docs), batch_size):
        try:
            add_documents(ss_docs[i:i+batch_size], ss_ids[i:i+batch_size], ss_metas[i:i+batch_size])
        except Exception as e:
            yield {"type": "error", "message": f"SS batch error: {e}"}

    final = count()
    yield {"type": "done", "count": final}


if __name__ == "__main__":
    for event in ingest():
        t = event.get("type")
        if t == "status":
            print(event["message"])
        elif t == "phase":
            print(f"\n{event['message']}")
        elif t == "progress":
            if event.get("phase") == "patents":
                if event["run_total"] % 500 == 0:
                    print(f"  Patents: {event['run_total']:,} indexed  (corpus: {event['total_corpus']:,})")
            else:
                print(f"  SS [{event['step']}/{event['total_steps']}] {event.get('domain', '')}")
        elif t == "done":
            print(f"\nDone! Corpus: {event['count']:,} documents")
        elif t == "error":
            print(f"  ERROR: {event['message']}")
