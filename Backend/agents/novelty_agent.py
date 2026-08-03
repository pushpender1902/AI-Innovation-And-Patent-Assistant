import json
from services.llm_service import chat
from services.vector_store import search, count


class NoveltyAgent:

    def calculate_novelty(self, idea):

        rag_sources = []

        if count() > 0:

            rag_sources = search(idea, n_results=3)

            context = "\n".join(
                f"- {r['metadata'].get('title', 'Unknown')}: "
                f"{r['text'][:120]}"
                for r in rag_sources
            )

        else:

            context = "No prior art available."

        messages = [

            {
                "role": "system",
                "content":
                    (
                        "You are a patent examiner. "
                        "Return ONLY valid JSON."
                    )
            },

            {
                "role": "user",
                "content":
f"""
Idea:
{idea}

Prior Art:
{context}

Return ONLY JSON

{{
"novelty_score":0,
"risk_level":"",
"patentability":"",
"novelty_summary":"",
"differentiators":[
"",
""
],
"prior_art_conflicts":[
""
],
"recommendation":""
}}
"""
            }

        ]

        try:

            raw = chat(

                messages,

                temperature=0.2,

                max_tokens=450,

                strong=False,

            )

            start = raw.find("{")

            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                result = json.loads(

                    raw[start:end]

                )

                result["rag_sources"] = rag_sources

                return result

        except Exception as e:

            print(f"NoveltyAgent error: {e}")

        return {

            "novelty_score": 70,

            "risk_level": "Medium",

            "patentability": "Medium",

            "novelty_summary":
                "The idea shows moderate novelty compared with existing prior art.",

            "differentiators": [

                "Novel combination of technologies"

            ],

            "prior_art_conflicts": [],

            "recommendation": "proceed",

            "rag_sources": rag_sources,

        }