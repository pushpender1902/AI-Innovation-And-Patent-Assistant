import time
from agents.innovation_agent import InnovationAgent
from agents.research_agent import ResearchAgent
from agents.patent_agent import PatentAgent
from agents.novelty_agent import NoveltyAgent
from agents.patent_draft_agent import PatentDraftAgent
from agents.claim_analysis_agent import ClaimAnalysisAgent
from agents.report_agent import ReportAgent
from services.idea_service import IdeaService
from services.llm_service import reset_usage, get_cost_summary


class CoordinatorAgent:

    def __init__(self):
        self.innovation_agent = InnovationAgent()
        self.research_agent = ResearchAgent()
        self.patent_agent = PatentAgent()
        self.novelty_agent = NoveltyAgent()
        self.patent_draft_agent = PatentDraftAgent()
        self.claim_analysis_agent = ClaimAnalysisAgent()
        self.report_agent = ReportAgent()
        self.idea_service = IdeaService()

    def _log_cost(self, idea, elapsed):
        summary = get_cost_summary()
        print(
            f"\n{'='*55}\n"
            f"  COST REPORT — \"{idea[:50]}\"\n"
            f"{'='*55}\n"
            f"  Fast calls (Qwen 7B)   : {summary['fast_calls']}  →  {summary['fast_tokens']:,} tokens  →  ${summary['fast_cost_usd']:.4f}\n"
            f"  Strong calls (Llama 70B): {summary['strong_calls']}  →  {summary['strong_tokens']:,} tokens  →  ${summary['strong_cost_usd']:.4f}\n"
            f"  Embed calls            : {summary['embed_calls']}  →  {summary['embed_tokens']:,} tokens  →  ${summary['embed_cost_usd']:.4f}\n"
            f"  Total tokens           : {summary['total_tokens']:,}\n"
            f"  TOTAL COST             : {summary['total_cost_display']}\n"
            f"  Wall time              : {elapsed:.1f}s\n"
            f"{'='*55}\n"
        )
        return summary

    def process_idea(self, idea):
        reset_usage()
        t0 = time.time()
        innovation = self.innovation_agent.analyze_idea(idea)
        research = self.research_agent.get_research(idea)
        patents = self.patent_agent.search_patents(idea)
        novelty = self.novelty_agent.calculate_novelty(idea)
        draft = self.patent_draft_agent.generate_draft(idea, innovation, novelty)
        claims_analysis = self.claim_analysis_agent.analyze_claims(
            draft.get("claims", []), idea, novelty.get("rag_sources", [])
        )
        report = self.report_agent.generate_report(
            innovation, research, patents, novelty, draft, claims_analysis
        )
        self._log_cost(idea, time.time() - t0)
        self.idea_service.save_idea(
            idea,
            innovation.get("domain", "Unknown"),
            innovation.get("score", 0),
            full_report=report,
        )
        return report

    def process_idea_stream(self, idea):
        reset_usage()
        t0 = time.time()
        yield "progress", {"message": "Running Innovation Analysis...", "step": 1, "total": 7}
        innovation = self.innovation_agent.analyze_idea(idea)
        yield "innovation", innovation

        yield "progress", {"message": "Fetching Research Papers...", "step": 2, "total": 7}
        research = self.research_agent.get_research(idea)
        yield "research", research

        yield "progress", {"message": "Searching Patent Database via RAG...", "step": 3, "total": 7}
        patents = self.patent_agent.search_patents(idea)
        yield "patents", patents

        yield "progress", {"message": "Calculating Novelty Score via RAG...", "step": 4, "total": 7}
        novelty = self.novelty_agent.calculate_novelty(idea)
        yield "novelty", novelty

        yield "progress", {"message": "Drafting Patent Application...", "step": 5, "total": 7}
        draft = self.patent_draft_agent.generate_draft(idea, innovation, novelty)
        yield "draft", draft

        yield "progress", {"message": "Analyzing Claim Strength...", "step": 6, "total": 7}
        claims_analysis = self.claim_analysis_agent.analyze_claims(
            draft.get("claims", []), idea, novelty.get("rag_sources", [])
        )
        yield "claims", claims_analysis

        yield "progress", {"message": "Generating Executive Report...", "step": 7, "total": 7}
        report = self.report_agent.generate_report(
            innovation, research, patents, novelty, draft, claims_analysis
        )
        cost = self._log_cost(idea, time.time() - t0)
        report["cost"] = cost
        self.idea_service.save_idea(
            idea,
            innovation.get("domain", "Unknown"),
            innovation.get("score", 0),
            full_report=report,
        )
        yield "done", report
