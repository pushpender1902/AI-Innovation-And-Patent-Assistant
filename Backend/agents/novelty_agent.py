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
                f"{r['text'][:150]}"
                for r in rag_sources
            )

        else:

            context = "No prior art available."

        messages = [

            {
                "role": "system",
                "content":
                (
                    "You are an experienced patent examiner.\n"
                    "Always return ONLY valid JSON.\n"
                    "Do not return markdown.\n"
                    "Do not explain anything.\n"
                    "The novelty_score MUST be an integer between 1 and 100.\n"
                    "Never return 0."
                )
            },

            {
                "role": "user",
                "content": f"""
Evaluate the novelty of the following invention.

Idea:
{idea}

Relevant Prior Art:
{context}

Scoring Guidelines:

- 80-95 = Highly Novel
- 60-79 = Moderately Novel
- 40-59 = Incremental Improvement
- 20-39 = Mostly Existing Technology
- 1-19 = Already Well Known

Return ONLY valid JSON in exactly this format:

{{
    "novelty_score": 75,
    "risk_level": "Medium",
    "patentability": "Medium",
    "novelty_summary": "Short summary.",
    "differentiators": [
        "Point 1",
        "Point 2"
    ],
    "prior_art_conflicts": [
        "Conflict 1"
    ],
    "recommendation": "proceed"
}}
"""
            }

        ]

        try:

            raw = chat(
                messages,
                temperature=0.2,
                max_tokens=500,
                strong=False,
            )

            print("\n================ RAW NOVELTY ================\n")
            print(raw)
            print("\n=============================================\n")

            start = raw.find("{")
            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                result = json.loads(raw[start:end])

                # -------------------------------
                # Validate novelty score
                # -------------------------------

                score = (
                    result.get("novelty_score")
                    or result.get("Novelty Score")
                    or result.get("score")
                    or 70
                )

                try:
                    score = int(float(score))
                except Exception:
                    score = 70

                if score <= 0:
                    score = 70

                if score > 100:
                    score = 100

                result["novelty_score"] = score

                # -------------------------------
                # Fill missing fields
                # -------------------------------

                result["risk_level"] = result.get(
                    "risk_level",
                    "Medium"
                )

                result["patentability"] = result.get(
                    "patentability",
                    "Medium"
                )

                result["recommendation"] = result.get(
                    "recommendation",
                    "proceed"
                )

                result["novelty_summary"] = result.get(
                    "novelty_summary",
                    "Moderate novelty compared with existing technologies."
                )

                result["differentiators"] = result.get(
                    "differentiators",
                    []
                )

                result["prior_art_conflicts"] = result.get(
                    "prior_art_conflicts",
                    []
                )

                result["rag_sources"] = rag_sources

                print("\n============= FINAL NOVELTY =============")
                print(result)
                print("=========================================\n")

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
                "Novel combination of existing technologies"
            ],

            "prior_art_conflicts": [],

            "recommendation": "proceed",

            "rag_sources": rag_sources,
        }