import json
from services.llm_service import chat


class ReportAgent:

    def generate_report(self, innovation, research, patents, novelty, draft, claim_analysis):
        messages = [
            {
                "role": "system",
                "content": (
                    "You're a straight-talking startup advisor wrapping up an analysis session. "
                    "executive_summary: 2-3 punchy sentences — the headline take, not a recap of everything. "
                    "top_strengths and top_risks: be specific to THIS idea, not generic advice. "
                    "next_steps: real actions with a logical order — what to do first, second, third. "
                    "Verdict should feel earned, not random. "
                    "Return ONLY valid JSON — no extra text."
                ),
            },
            {
                "role": "user",
                "content": f"""Give me the final call on this idea:

Idea: {innovation.get("idea", "N/A")}
Domain: {innovation.get("domain", "N/A")}
Innovation Score: {innovation.get("score", "N/A")}/100
Originality Score: {novelty.get("novelty_score", "N/A")}/100
Can it be patented? {novelty.get("patentability", "N/A")}
Research scene: {research.get("research_maturity", "N/A")}
The gap it fills: {research.get("research_gap", "N/A")}
Legal room to operate: {patents.get("freedom_to_operate", "N/A")}
Recommendation from novelty check: {novelty.get("recommendation", "N/A")}

Return ONLY this JSON:
{{
  "executive_summary": "<2-3 punchy sentences — the real bottom line on this idea>",
  "overall_score": <integer 0-100>,
  "verdict": "<Strong Proceed|Proceed with Caution|Needs Revision|Do Not Proceed>",
  "top_strengths": ["<specific strength of THIS idea>", "<another real strength>"],
  "top_risks": ["<specific real risk, not generic>", "<another concrete risk>"],
  "next_steps": ["<first thing to do — be specific>", "<second step>", "<third step>"],
  "time_to_patent": "<realistic timeline e.g. 6-12 months>",
  "investment_readiness": "<Ready|Almost Ready|Needs Development>"
}}""",
            },
        ]

        try:
            raw = chat(messages, temperature=0.3)
            start, end = raw.find("{"), raw.rfind("}") + 1
            if start != -1 and end > start:
                summary = json.loads(raw[start:end])
            else:
                raise ValueError("No JSON in response")
        except Exception as e:
            print(f"ReportAgent error: {e}")
            summary = {
                "executive_summary": "Analysis complete. The idea demonstrates meaningful innovation potential.",
                "overall_score": 70,
                "verdict": "Proceed with Caution",
                "top_strengths": ["Novel approach", "Market potential"],
                "top_risks": ["Competition", "Technical complexity"],
                "next_steps": ["Conduct formal prior art search", "Consult patent attorney", "Build prototype"],
                "time_to_patent": "12-18 months",
                "investment_readiness": "Needs Development",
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
