import json
from services.llm_service import chat


class InnovationAgent:

    def analyze_idea(self, idea):
        messages = [
            {
                "role": "system",
                "content": (
                    "You're a sharp startup mentor who's seen thousands of ideas. "
                    "Give real, direct takes — no corporate fluff. Write like a smart friend texting advice, not a consultant writing a report. "
                    "Keep every text field short, punchy, and useful. No filler sentences. "
                    "Return ONLY valid JSON — no extra text, no markdown."
                ),
            },
            {
                "role": "user",
                "content": f"""Break down this idea: "{idea}"

Write short and punchy — 1 sentence max per text field, bullet-style for lists.
key_innovations: what's actually new here (not generic)
target_market: who specifically buys this, be specific
challenges: real blockers, not obvious stuff

Return ONLY this JSON:
{{
  "domain": "<primary tech domain>",
  "sub_domain": "<specific sub-field>",
  "innovation_potential": "<High|Medium|Low>",
  "market_potential": "<High|Medium|Low>",
  "feasibility": "<High|Medium|Low>",
  "key_innovations": ["<what's actually new — be specific>", "<second real differentiator>", "<third>"],
  "target_market": "<exactly who buys this and why they care>",
  "challenges": ["<real blocker 1, not obvious>", "<real blocker 2>"],
  "score": <integer 0-100>
}}""",
            },
        ]

        try:
            raw = chat(messages, temperature=0.3)
            start, end = raw.find("{"), raw.rfind("}") + 1
            if start != -1 and end > start:
                result = json.loads(raw[start:end])
                result["idea"] = idea
                return result
        except Exception as e:
            print(f"InnovationAgent error: {e}")

        return {
            "idea":   idea,
            "domain": "Technology",
            "sub_domain": "General",
            "innovation_potential": "Medium",
            "market_potential": "Medium",
            "feasibility": "Medium",
            "key_innovations": ["Novel approach", "Technical advancement", "Market fit"],
            "target_market": "Enterprise and consumer markets",
            "challenges": ["Technical complexity", "Market adoption"],
            "score": 65,
        }
