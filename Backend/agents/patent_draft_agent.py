import json
from services.llm_service import chat


class PatentDraftAgent:

    def generate_draft(self, idea, innovation_data=None, novelty_data=None):

        innovation_data = innovation_data or {}
        novelty_data = novelty_data or {}

        domain = innovation_data.get("domain", "Technology")

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a patent attorney. "
                    "Return ONLY valid JSON. "
                    "Be brief."
                ),
            },
            {
                "role": "user",
                "content": f"""
Create a short patent draft.

Idea:
{idea}

Domain:
{domain}

Return ONLY:

{{
"title":"",
"abstract":"",
"claims":[
"Independent claim",
"Dependent claim"
]
}}
""",
            },
        ]

        try:

            print(">>> Patent Draft START")

            raw = chat(
                messages,
                temperature=0.2,
                max_tokens=220,
                strong=False,
            )

            print(">>> Patent Draft RESPONSE")
            print(raw)

            start = raw.find("{")
            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                result = json.loads(raw[start:end])

                print(">>> Patent Draft END")

                return {
                    "title": result.get("title", ""),
                    "abstract": result.get("abstract", ""),
                    "technical_field": domain,
                    "background": "",
                    "summary": "",
                    "claims": result.get("claims", []),
                    "detailed_description": "",
                    "advantages": [],
                }

        except Exception as e:

            print("PatentDraftAgent:", e)

        return {
            "title": f"System for {idea}",
            "abstract": f"A system for {idea}.",
            "technical_field": domain,
            "background": "",
            "summary": "",
            "claims": [
                "An independent claim.",
                "A dependent claim."
            ],
            "detailed_description": "",
            "advantages": [],
        }