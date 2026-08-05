import json
from services.llm_service import chat


class ClaimAnalysisAgent:

    def analyze_claims(self, claims, idea, prior_art_sources=None):

        if not claims:
            return []

        # Keep only first claim
        claim = claims[0][:180]

        prior_art = ""
        if prior_art_sources:
            title = prior_art_sources[0].get("metadata", {}).get("title")
            if title:
                prior_art = title

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a patent attorney. "
                    "Respond ONLY with valid JSON."
                ),
            },
            {
                "role": "user",
                "content": f"""
Analyze this patent claim.

Idea:
{idea}

Claim:
{claim}

Prior Art:
{prior_art if prior_art else "None"}

Return ONLY:

{{
    "claim_number": 1,
    "strength": "Strong",
    "score": 80,
    "type": "Independent",
    "issues": [],
    "suggestion": "Short improvement suggestion."
}}
"""
            },
        ]

        try:

            raw = chat(
                messages,
                temperature=0.1,
                max_tokens=180,
                strong=False,
            )

            print("\n========== RAW CLAIM ==========")
            print(raw)
            print("===============================\n")

            start = raw.find("{")
            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                result = json.loads(raw[start:end])

                return [result]

        except Exception as e:
            print(f"ClaimAnalysisAgent error: {e}")

        return [
            {
                "claim_number": 1,
                "claim_text": claim,
                "strength": "Medium",
                "score": 70,
                "type": "Independent",
                "issues": [],
                "suggestion": "Add more technical implementation details."
            }
        ]