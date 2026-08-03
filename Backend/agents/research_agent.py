import json
from services.llm_service import chat
from services.research_service import ResearchService


class ResearchAgent:

    def __init__(self):
        self.research_service = ResearchService()

    def get_research(self, idea):

        papers = self.research_service.search_papers(idea)

        # Only use the first 3 papers to reduce prompt size
        papers = papers[:3]

        papers_text = "\n".join(
            f"- {p.get('title', 'Unknown')} ({p.get('year', 'N/A')})"
            for p in papers
        )

        messages = [

            {
                "role": "system",
                "content":
                    (
                        "You are an AI research analyst. "
                        "Return ONLY valid JSON."
                    )
            },

            {
                "role": "user",
                "content":
f"""
Idea:
{idea}

Related Papers:
{papers_text if papers_text else "None"}

Return ONLY JSON

{{
"topic":"{idea}",
"research_maturity":"",
"key_themes":[
"",
"",
""
],
"research_gap":"",
"summary":"",
"papers":[]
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

                # Always return the real papers from Semantic Scholar
                result["papers"] = papers

                return result

        except Exception as e:

            print(f"ResearchAgent error: {e}")

        return {

            "topic": idea,

            "research_maturity": "Growing",

            "key_themes": [

                "Innovation",

                "Technology",

                "Research"

            ],

            "research_gap":
                "Further investigation is recommended.",

            "summary":
                "This is an active research area with increasing interest.",

            "papers": papers,

        }