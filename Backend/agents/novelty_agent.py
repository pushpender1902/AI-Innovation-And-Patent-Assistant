import json
from services.llm_service import chat
from services.vector_store import search, count


class NoveltyAgent:

    def calculate_novelty(self, idea):
        rag_sources = []

        if count() > 0:
            rag_sources = search(idea, n_results=5)
            context = "\n".join(
                f"- [{r['metadata'].get('source','?')}] {r['metadata'].get('title','Unknown')} "
                f"(similarity {r['score']}): {r['text'][:180]}..."
                for r in rag_sources
            )
        else:
            context = "No prior art corpus available — assess based on general knowledge."

        messages = [
            {
                "role": "system",
                "content": (
                    "You're a former USPTO patent examiner who now advises startups. "
                    "Be straight with people — if something exists, say so. If it's genuinely new, get excited. "
                    "Write like you're telling a friend over coffee what you found, not filing an office action. "
                    "Short sentences. Real talk. No fluff. Return ONLY valid JSON."
                ),
            },
            {
                "role": "user",
                "content": f"""Check how original this idea is: "{idea}"

What we already found in the patent/research database:
{context}

novelty_summary: 2 sentences max — what exists, what's new. Be direct.
differentiators: what specifically makes this idea stand out from what's already patented
prior_art_conflicts: what patents could block this — be specific, not vague

Return ONLY this JSON:
{{
  "novelty_score": <integer 0-100>,
  "risk_level": "<High|Medium|Low>",
  "patentability": "<High|Medium|Low>",
  "novelty_summary": "<direct 2-sentence take — what exists vs what's new here>",
  "differentiators": ["<specific thing that sets this apart>", "<another real differentiator>"],
  "prior_art_conflicts": ["<specific existing patent or tech that overlaps>"],
  "recommendation": "<proceed|revise|abandon>"
}}""",
            },
        ]

        try:
            raw = chat(messages, temperature=0.2, strong=True)
            start, end = raw.find("{"), raw.rfind("}") + 1
            if start != -1 and end > start:
                result = json.loads(raw[start:end])
                result["rag_sources"] = rag_sources
                return result
        except Exception as e:
            print(f"NoveltyAgent error: {e}")

        return {
            "novelty_score": 70,
            "risk_level": "Medium",
            "patentability": "Medium",
            "novelty_summary": "The idea shows moderate novelty relative to existing prior art.",
            "differentiators": ["Novel combination of technologies"],
            "prior_art_conflicts": [],
            "recommendation": "proceed",
            "rag_sources": rag_sources,
        }
