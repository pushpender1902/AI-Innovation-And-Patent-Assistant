import json
from services.llm_service import chat
from services.research_service import ResearchService


class ResearchAgent:

    def __init__(self):
        self.research_service = ResearchService()

    def get_research(self, idea):

        # Fetch papers
        papers = self.research_service.search_papers(idea)

        # Only keep top 2 papers
        papers = papers[:2]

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
                "content": f"""
Idea:
{idea}

Related Papers:
{papers_text if papers_text else "None"}

Summarize briefly.

Return ONLY JSON:

{{
    "research_maturity":"",
    "key_themes":[
        "",
        ""
    ],
    "research_gap":"",
    "summary":""
}}
"""
            }

        ]

        try:

            raw = chat(
                messages,
                temperature=0.1,
                max_tokens=180,
                strong=False,
            )

            start = raw.find("{")
            end = raw.rfind("}") + 1

            if start != -1 and end > start:

                result = json.loads(raw[start:end])

                result["topic"] = idea

                # Always attach real papers
                result["papers"] = papers

                return result

        except Exception as e:

            print(f"ResearchAgent error: {e}")

        return {

            "topic": idea,

            "research_maturity": "Growing",

            "key_themes": [

                "Artificial Intelligence",

                "Innovation"

            ],

            "research_gap":
                "More practical validation is required.",

            "summary":
                "The research area is active and continuously evolving.",

            "papers": papers,

        }