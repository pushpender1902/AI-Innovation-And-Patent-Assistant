import json
from services.llm_service import chat
from services.vector_store import search, count
from services.patent_service import search_real_patents
from services.epo_service import search_patents as epo_search


class PatentAgent:

    def search_patents(self, idea):
        # --- RAG: semantic search over local ChromaDB corpus ---
        rag_sources = []
        prior_art_titles = "No corpus available."
        if count() > 0:
            rag_sources = search(idea, n_results=8)
            prior_art_titles = "\n".join(
                f"- {r['metadata'].get('title', 'N/A')} (score: {r['score']})"
                for r in rag_sources
            )

        # --- Source 1: USPTO patents from ChromaDB (semantic similarity) ---
        real_patents = search_real_patents(idea, limit=5)

        # --- Source 2: EPO OPS real-time search (enrichment) ---
        epo_patents = epo_search(idea, limit=5)

        print(f"[PatentAgent] USPTO={len(real_patents)} EPO={len(epo_patents)}")

        # Merge: USPTO first, then EPO; dedupe by patent_id
        seen_ids = set()
        combined = []
        for p in real_patents + epo_patents:
            pid = p.get("patent_id", "")
            if pid and pid not in seen_ids:
                seen_ids.add(pid)
                combined.append(p)

        combined_text = "\n".join(
            f"- [{p['source']}] {p['patent_id']}: {p['title']} ({p.get('year', 'N/A')})"
            for p in combined
        ) if combined else "None found."

        # Build a numbered list so the LLM can reference by index
        patent_list_text = "\n".join(
            f"{i+1}. [{p['source']}] {p['patent_id']}: {p['title']} ({p.get('year','N/A')})"
            for i, p in enumerate(combined)
        ) if combined else "None found."

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a patent search specialist and IP attorney. "
                    "Assess ALL provided patents for relevance to the idea. "
                    "Return ONLY valid JSON — no extra text."
                ),
            },
            {
                "role": "user",
                "content": f"""Patent search for: "{idea}"

Retrieved patents (USPTO local corpus + EPO OPS live):
{patent_list_text}

Semantically similar prior art from corpus:
{prior_art_titles}

Annotate EVERY patent from the list above with relevance and conflict_reason.
Return ONLY this JSON:
{{
  "ipc_classes": ["<IPC class e.g. G06N 3/08>", "<IPC class 2>"],
  "cpc_classes": ["<CPC class 1>", "<CPC class 2>"],
  "similar_patents": [
    {{"patent_id": "<exact ID from list>", "title": "<title>", "relevance": "<High|Medium|Low>", "year": <year or 0>, "conflict_reason": "<one sentence why it conflicts or relates>"}},
    ... one entry per patent above ...
  ],
  "freedom_to_operate": "<FTO assessment>",
  "white_space": "<areas not covered by existing patents>"
}}""",
            },
        ]

        # Lookup map for url + source enrichment
        real_url_map = {p["patent_id"]: p for p in combined}

        try:
            raw = chat(messages, temperature=0.3)
            start, end = raw.find("{"), raw.rfind("}") + 1
            if start != -1 and end > start:
                result = json.loads(raw[start:end])
                # Enrich LLM output with real urls/sources; fill in any missed patents
                annotated_ids = {p.get("patent_id", "").strip() for p in result.get("similar_patents", [])}
                for p in result.get("similar_patents", []):
                    pid = p.get("patent_id", "").strip()
                    if pid in real_url_map:
                        src = real_url_map[pid]
                        p["url"]    = src["url"]
                        p["source"] = src["source"]
                        p["abstract"] = src.get("abstract", "")
                    else:
                        p["url"]    = f"https://patents.google.com/?q={p.get('title','').replace(' ','+')}"
                        p["source"] = "AI Generated"
                # Append any patents the LLM dropped (keeps all sources visible)
                for p in combined:
                    if p["patent_id"] not in annotated_ids:
                        result["similar_patents"].append({
                            **p,
                            "relevance": "Medium",
                            "conflict_reason": "Retrieved from patent database",
                        })
                result["topic"]              = idea
                result["rag_sources"]        = rag_sources
                result["real_patents_found"] = len(combined)
                result["epo_patents_found"]  = len(epo_patents)
                return result
        except Exception as e:
            print(f"PatentAgent error: {e}")

        # LLM failed — return all merged patents directly
        similar = [
            {**p, "relevance": "Medium", "conflict_reason": "Retrieved from patent database"}
            for p in combined
        ]
        return {
            "topic":              idea,
            "ipc_classes":        ["G06N", "G06F"],
            "cpc_classes":        ["G06N 3/08"],
            "similar_patents":    similar,
            "freedom_to_operate": "Assessment unavailable",
            "white_space":        "Further research required",
            "rag_sources":        rag_sources,
            "real_patents_found": len(combined),
            "epo_patents_found":  len(epo_patents),
        }
