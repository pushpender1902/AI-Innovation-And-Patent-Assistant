import json
from services.llm_service import chat


class ClaimAnalysisAgent:

    def analyze_claims(self, claims, idea, prior_art_sources=None):

        if not claims:
            return []

        # Only keep first 2 claims
        claims = claims[:2]

        # Only keep first 2 prior-art titles
        prior_art = []

        if prior_art_sources:

            for src in prior_art_sources[:2]:

                title = src.get("metadata", {}).get("title")

                if title:
                    prior_art.append(title)

        prior_art_text = "\n".join(f"- {t}" for t in prior_art)

        claims_text = "\n".join(

            f"{i+1}. {claim[:250]}"

            for i, claim in enumerate(claims)

        )

        messages = [

            {
                "role": "system",
                "content":
                    "You are a patent attorney. "
                    "Return ONLY valid JSON."
            },

            {
                "role": "user",
                "content": f"""
Idea:
{idea}

Claims:
{claims_text}

Prior Art:
{prior_art_text if prior_art_text else "None"}

Return ONLY this JSON:

[
  {{
    "claim_number":1,
    "claim_text":"",
    "strength":"Strong",
    "score":80,
    "type":"Independent",
    "issues":[],
    "suggestion":""
  }}
]
"""
            }

        ]

        try:

            raw = chat(

                messages,

                temperature=0.2,

                max_tokens=350,

                strong=False

            )

            start = raw.find("[")

            end = raw.rfind("]") + 1

            if start != -1 and end > start:

                return json.loads(

                    raw[start:end]

                )

        except Exception as e:

            print(f"ClaimAnalysisAgent error: {e}")

        # Fallback
        return [

            {
                "claim_number": i + 1,
                "claim_text": claim,
                "strength": "Medium",
                "score": 70,
                "type": "Independent" if i == 0 else "Dependent",
                "issues": [],
                "suggestion": "Consider adding more technical limitations."
            }

            for i, claim in enumerate(claims)

        ]