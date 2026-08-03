import json
from services.llm_service import chat


class PatentDraftAgent:

    def generate_draft(self, idea, innovation_data=None, novelty_data=None):

        innovation_data = innovation_data or {}
        novelty_data = novelty_data or {}

        domain = innovation_data.get("domain", "Technology")

        key_innovations = innovation_data.get("key_innovations", [])[:3]

        differentiators = novelty_data.get("differentiators", [])[:3]

        messages = [

            {
                "role": "system",
                "content":
                    (
                        "You are an experienced patent attorney. "
                        "Generate ONLY valid JSON. "
                        "Keep responses concise and professional."
                    )
            },

            {
                "role": "user",
                "content":
f"""
Idea:
{idea}

Domain:
{domain}

Key Innovations:
{", ".join(key_innovations) if key_innovations else "None"}

Novel Features:
{", ".join(differentiators) if differentiators else "None"}

Return ONLY this JSON:

{{
"title":"",
"abstract":"",
"technical_field":"",
"background":"",
"summary":"",
"claims":[
"",
"",
"",
""
],
"detailed_description":"",
"advantages":[
"",
"",
""
]
}}
"""
            }

        ]

        try:

            raw = chat(

                messages,

                temperature=0.25,

                max_tokens=700,

                strong=False,

            )

            start = raw.find("{")

            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                return json.loads(

                    raw[start:end]

                )

        except Exception as e:

            print(f"PatentDraftAgent error: {e}")

        return {

            "title": f"System and Method for {idea}",

            "abstract":
                f"A patent application describing a novel approach for {idea}.",

            "technical_field": domain,

            "background":
                "Existing solutions have limitations in efficiency, scalability and automation.",

            "summary":
                f"The invention introduces an improved solution for {idea}.",

            "claims": [

                "A system configured to implement the proposed invention.",

                "The system of claim 1 wherein processing is automated.",

                "A method for executing the invention.",

                "The method of claim 3 further comprising optimization."

            ],

            "detailed_description":
                f"The invention provides a scalable architecture for {idea}.",

            "advantages": [

                "Higher efficiency",

                "Improved scalability",

                "Lower operational cost"

            ]

        }