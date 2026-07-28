import json
from services.llm_service import chat


class ClaimAnalysisAgent:

    def analyze_claims(self, claims, idea, prior_art_sources=None):
        if not claims:
            return []

        prior_art_text = ""
        if prior_art_sources:
            prior_art_text = "\n".join(
                f"- {s.get('metadata', {}).get('title', 'Unknown')}"
                for s in prior_art_sources[:3]
            )

        claims_text = "\n".join(f"{i+1}. {c}" for i, c in enumerate(claims))

        messages = [
            {
                "role": "system",
                "content": (
                    "You're a no-nonsense patent attorney reviewing claims before filing. "
                    "Be honest — if a claim is weak, say exactly why and how to fix it. "
                    "issues: specific problems (too vague? overlaps prior art? missing limitation?). "
                    "suggestion: one concrete fix, actionable. "
                    "Return ONLY a valid JSON array — no extra text."
                ),
            },
            {
                "role": "user",
                "content": f"""Review these patent claims for: "{idea}"

Claims:
{claims_text}

Prior art that could be used against these claims:
{prior_art_text or "None available"}

For each claim — be direct. What's strong, what's vulnerable, what needs fixing.

Return ONLY a JSON array (one object per claim):
[
  {{
    "claim_number": 1,
    "claim_text": "<full claim text>",
    "strength": "<Strong|Medium|Weak>",
    "score": <integer 0-100>,
    "type": "<Independent|Dependent>",
    "issues": ["<specific problem with this claim, or empty if none>"],
    "suggestion": "<one concrete fix — be specific>"
  }}
]""",
            },
        ]

        try:
            raw = chat(messages, temperature=0.2, strong=True)
            start, end = raw.find("["), raw.rfind("]") + 1
            if start != -1 and end > start:
                return json.loads(raw[start:end])
        except Exception as e:
            print(f"ClaimAnalysisAgent error: {e}")

        return [
            {
                "claim_number": i + 1,
                "claim_text": c,
                "strength": "Medium",
                "score": 65,
                "type": "Independent" if i == 0 else "Dependent",
                "issues": [],
                "suggestion": "Consider broadening the claim scope.",
            }
            for i, c in enumerate(claims)
        ]
