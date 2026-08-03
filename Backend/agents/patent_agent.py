import json

from services.llm_service import chat
from services.vector_store import search, count
from services.patent_service import search_real_patents
from services.epo_service import search_patents as epo_search


class PatentAgent:

    def search_patents(self, idea):

        # -----------------------------
        # Local RAG Search
        # -----------------------------
        rag_sources = []

        prior_art_titles = "No corpus available."

        if count() > 0:

            rag_sources = search(
                idea,
                n_results=3
            )

            prior_art_titles = "\n".join(
                f"- {r['metadata'].get('title','N/A')}"
                for r in rag_sources
            )

        # -----------------------------
        # Local USPTO
        # -----------------------------
        real_patents = search_real_patents(
            idea,
            limit=2
        )

        # -----------------------------
        # EPO Search
        # -----------------------------
        epo_patents = epo_search(
            idea,
            limit=2
        )

        print(
            f"[PatentAgent] USPTO={len(real_patents)} "
            f"EPO={len(epo_patents)}"
        )

        # -----------------------------
        # Merge Results
        # -----------------------------
        combined = []

        seen = set()

        for patent in real_patents + epo_patents:

            pid = patent.get("patent_id", "")

            if pid and pid not in seen:

                seen.add(pid)

                combined.append(patent)

        patent_list_text = "\n".join(

            f"{i+1}. {p['patent_id']} | {p['title']}"

            for i, p in enumerate(combined)

        )

        if not patent_list_text:
            patent_list_text = "None"

        # -----------------------------
        # Small Prompt
        # -----------------------------
        messages = [

            {
                "role": "system",
                "content":
                    "You are a patent analyst."
                    "Return ONLY valid JSON."
            },

            {
                "role": "user",
                "content": f"""

Idea

{idea}

Patents

{patent_list_text}

Prior Art

{prior_art_titles}

Return ONLY JSON.

{{
"ipc_classes":[],
"cpc_classes":[],
"similar_patents":[],
"freedom_to_operate":"",
"white_space":""
}}

"""
            }

        ]

        lookup = {

            p["patent_id"]: p

            for p in combined

        }

        # -----------------------------
        # LLM
        # -----------------------------
        try:

            raw = chat(

                messages,

                temperature=0.2,

                max_tokens=500,

                strong=False

            )

            start = raw.find("{")

            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                result = json.loads(

                    raw[start:end]

                )

                annotated = {

                    p.get("patent_id", "").strip()

                    for p in result.get(
                        "similar_patents",
                        []
                    )

                }

                for p in result.get(
                    "similar_patents",
                    []
                ):

                    pid = p.get(
                        "patent_id",
                        ""
                    ).strip()

                    if pid in lookup:

                        src = lookup[pid]

                        p["url"] = src["url"]

                        p["source"] = src["source"]

                        p["abstract"] = src.get(
                            "abstract",
                            ""
                        )

                    else:

                        p["url"] = ""

                        p["source"] = "AI"

                for p in combined:

                    if p["patent_id"] not in annotated:

                        result.setdefault(
                            "similar_patents",
                            []
                        ).append({

                            **p,

                            "relevance": "Medium",

                            "conflict_reason":
                                "Retrieved from patent search"

                        })

                result["topic"] = idea

                result["rag_sources"] = rag_sources

                result["real_patents_found"] = len(combined)

                result["epo_patents_found"] = len(epo_patents)

                return result

        except Exception as e:

            print(f"PatentAgent error: {e}")

        # -----------------------------
        # Fallback
        # -----------------------------
        return {

            "topic": idea,

            "ipc_classes": [],

            "cpc_classes": [],

            "similar_patents": [

                {

                    **p,

                    "relevance": "Medium",

                    "conflict_reason":
                        "Retrieved from patent database"

                }

                for p in combined

            ],

            "freedom_to_operate":
                "Assessment unavailable.",

            "white_space":
                "Further patent research required.",

            "rag_sources": rag_sources,

            "real_patents_found": len(combined),

            "epo_patents_found": len(epo_patents)

        }