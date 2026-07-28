import json
from services.llm_service import chat
from services.research_service import ResearchService


class ResearchAgent:

    def __init__(self):
        self.research_service = ResearchService()

    def get_research(self, idea):
        papers = self.research_service.search_papers(idea)

        papers_text = "\n".join(
            f"- {p.get('title', 'Unknown')} ({p.get('year', 'N/A')})"
            for p in papers
        )

        messages = [
            {
                "role": "system",
                "content": (
                    "You're a smart researcher friend who keeps up with everything. "
                    "Explain what's happening in a field like you're catching someone up at lunch — quick, clear, no jargon. "
                    "research_gap should be specific and exciting, not generic. "
                    "Return ONLY valid JSON — no extra text."
                ),
            },
            {
                "role": "user",
                "content": f"""What's the research scene look like for: "{idea}"

Papers we found:
{papers_text or "None found"}

summary: 2 sentences — what's the state of research, is it hot or quiet?
research_gap: what specific hole does this idea fill that nobody's solved yet?
key_themes: the 3 main things researchers are focused on in this space

Return ONLY this JSON:
{{
  "topic": "{idea}",
  "research_maturity": "<Emerging|Growing|Mature>",
  "key_themes": ["<theme 1>", "<theme 2>", "<theme 3>"],
  "research_gap": "<the specific unsolved problem this idea tackles>",
  "summary": "<2 sentences: where is this field right now and why does it matter>",
  "papers": {json.dumps(papers)}
}}""",
            },
        ]

        try:
            raw = chat(messages, temperature=0.3)
            start, end = raw.find("{"), raw.rfind("}") + 1
            if start != -1 and end > start:
                return json.loads(raw[start:end])
        except Exception as e:
            print(f"ResearchAgent error: {e}")

        return {
            "topic": idea,
            "research_maturity": "Growing",
            "key_themes": ["Innovation", "Technology", "Research"],
            "research_gap": "Further investigation needed",
            "summary": "Active research area with growing interest.",
            "papers": papers,
        }
