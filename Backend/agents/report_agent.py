import json
from services.llm_service import chat


class ReportAgent:

    def generate_report(
        self,
        innovation,
        research,
        patents,
        novelty,
        draft,
        claim_analysis,
    ):

        messages = [

            {
                "role": "system",
                "content":
                    (
                        "You are an expert innovation consultant. "
                        "Return ONLY valid JSON. "
                        "Keep the response concise and professional."
                    )
            },

            {
                "role": "user",
                "content":
f"""
Idea: {innovation.get("idea","N/A")}

Domain: {innovation.get("domain","N/A")}

Innovation Score: {innovation.get("score",70)}

Novelty Score: {novelty.get("novelty_score",70)}

Patentability:
{novelty.get("patentability","Unknown")}

Freedom To Operate:
{patents.get("freedom_to_operate","Unknown")}

Return ONLY JSON

{{
"executive_summary":"",
"overall_score":0,
"verdict":"",
"top_strengths":[
"",
""
],
"top_risks":[
"",
""
],
"next_steps":[
"",
"",
""
],
"time_to_patent":"",
"investment_readiness":""
}}
"""
            }

        ]

        try:

            raw = chat(

                messages,

                temperature=0.25,

                max_tokens=400,

                strong=False,

            )

            start = raw.find("{")

            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                summary = json.loads(

                    raw[start:end]

                )

            else:

                raise ValueError("Invalid JSON")

        except Exception as e:

            print(f"ReportAgent error: {e}")

            summary = {

                "executive_summary":
                    "The idea demonstrates promising innovation potential but requires further validation.",

                "overall_score": 72,

                "verdict":
                    "Proceed with Caution",

                "top_strengths": [

                    "Innovative solution",

                    "Potential market demand"

                ],

                "top_risks": [

                    "Requires prototype validation",

                    "Patent landscape needs deeper analysis"

                ],

                "next_steps": [

                    "Build a working prototype",

                    "Conduct a detailed patent search",

                    "Consult a patent attorney"

                ],

                "time_to_patent":
                    "12-18 months",

                "investment_readiness":
                    "Needs Development",

            }

        return {

            "innovation_analysis": innovation,

            "research_summary": research,

            "patent_search": patents,

            "novelty_analysis": novelty,

            "patent_draft": draft,

            "claim_analysis": claim_analysis,

            "final_report": summary,

        }