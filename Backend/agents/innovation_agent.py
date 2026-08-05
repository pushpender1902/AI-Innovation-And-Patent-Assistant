import json
from services.llm_service import chat


class InnovationAgent:

    def analyze_idea(self, idea):

        messages = [

            {
                "role": "system",
                "content":
                    (
                        "You are a senior innovation analyst. "
                        "Evaluate ideas objectively. "
                        "Always return ONLY valid JSON."
                    )
            },

            {
                "role": "user",
                "content": f"""
Idea:
{idea}

Analyze this idea and evaluate its innovation.

Innovation Score Guidelines:

90-100 = Breakthrough innovation with strong commercial potential

75-89 = Highly innovative with clear differentiation

60-74 = Moderately innovative with meaningful improvements

40-59 = Incremental innovation

20-39 = Minor innovation

0-19 = Common or already existing idea

IMPORTANT:
The score MUST always be between 0 and 100.

Return ONLY this JSON:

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

                result = json.loads(raw[start:end])

                result["idea"] = idea

                score = result.get("score", 0)

                # Normalize score if model returns 0-10 scale
                if isinstance(score, (int, float)):
                    if score <= 10:
                        score = score * 10

                    score = max(0, min(100, score))

                else:
                    score = 60

                result["score"] = round(score)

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