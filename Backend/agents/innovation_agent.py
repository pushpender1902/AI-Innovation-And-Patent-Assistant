import json
from services.llm_service import chat


class InnovationAgent:

    def analyze_idea(self, idea):

        messages = [

            {
                "role": "system",
                "content":
                    (
                        "You are an innovation analyst. "
                        "Return ONLY valid JSON."
                    )
            },

            {
                "role": "user",
                "content":
f"""
Idea:
{idea}

Return ONLY JSON

{{
"domain":"",
"sub_domain":"",
"innovation_potential":"",
"market_potential":"",
"feasibility":"",
"key_innovations":[
"",
"",
""
],
"target_market":"",
"challenges":[
"",
""
],
"score":0
}}
"""
            }

        ]

        try:

            raw = chat(

                messages,

                temperature=0.2,

                max_tokens=350,

                strong=False,

            )

            start = raw.find("{")

            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                result = json.loads(

                    raw[start:end]

                )

                result["idea"] = idea

                return result

        except Exception as e:

            print(f"InnovationAgent error: {e}")

        return {

            "idea": idea,

            "domain": "Technology",

            "sub_domain": "General",

            "innovation_potential": "Medium",

            "market_potential": "Medium",

            "feasibility": "Medium",

            "key_innovations": [

                "Novel approach",

                "Technical advancement",

                "Improved efficiency"

            ],

            "target_market":
                "Businesses and consumers",

            "challenges": [

                "Technical implementation",

                "Market adoption"

            ],

            "score": 65,

        }