import time
import logging

from agents.innovation_agent import InnovationAgent
from agents.research_agent import ResearchAgent
from agents.patent_agent import PatentAgent
from agents.novelty_agent import NoveltyAgent
from agents.patent_draft_agent import PatentDraftAgent
from agents.claim_analysis_agent import ClaimAnalysisAgent
from agents.report_agent import ReportAgent

from services.idea_service import IdeaService
from services.llm_service import reset_usage, get_cost_summary


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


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
            f"\n{'='*60}\n"
            f"AI PATENT ASSISTANT REPORT\n"
            f"{'='*60}\n"
            f"Idea              : {idea[:60]}\n"
            f"Execution Time    : {elapsed:.2f}s\n"
            f"Fast Calls        : {summary['fast_calls']}\n"
            f"Strong Calls      : {summary['strong_calls']}\n"
            f"Embedding Calls   : {summary['embed_calls']}\n"
            f"Total Tokens      : {summary['total_tokens']:,}\n"
            f"Estimated Cost    : {summary['total_cost_display']}\n"
            f"{'='*60}\n"
        )

        return summary

    # =====================================================
    # NORMAL FLOW
    # =====================================================

    def process_idea(self, idea):

        reset_usage()

        start_time = time.time()

        logger.info("InnovationAgent")
        innovation = self.innovation_agent.analyze_idea(idea)

        logger.info("ResearchAgent")
        research = self.research_agent.get_research(idea)

        logger.info("PatentAgent")
        patents = self.patent_agent.search_patents(idea)

        logger.info("NoveltyAgent")
        novelty = self.novelty_agent.calculate_novelty(idea)

        logger.info("PatentDraftAgent")
        draft = self.patent_draft_agent.generate_draft(
            idea,
            innovation,
            novelty,
        )

        logger.info("ClaimAnalysisAgent")
        claims_analysis = self.claim_analysis_agent.analyze_claims(
            draft.get("claims", []),
            idea,
            novelty.get("rag_sources", []),
        )

        logger.info("ReportAgent")
        report = self.report_agent.generate_report(
            innovation,
            research,
            patents,
            novelty,
            draft,
            claims_analysis,
        )

        elapsed = time.time() - start_time

        report["execution_time"] = round(elapsed, 2)

        report["cost"] = self._log_cost(
            idea,
            elapsed,
        )

        try:

            self.idea_service.save_idea(
                idea,
                innovation.get("domain", "Unknown"),
                innovation.get("score", 0),
                full_report=report,
            )

        except Exception as e:

            logger.error(f"Database save failed: {e}")

        return report

    # =====================================================
    # STREAMING FLOW
    # =====================================================

    def process_idea_stream(self, idea):

        reset_usage()

        start_time = time.time()

        # STEP 1
        yield "progress", {
            "message": "Running Innovation Analysis...",
            "step": 1,
            "total": 7,
        }

        print("\n========== STEP 1 ==========")

        innovation = self.innovation_agent.analyze_idea(idea)

        print("Innovation DONE")

        yield "innovation", innovation

        # STEP 2
        yield "progress", {
            "message": "Fetching Research Papers...",
            "step": 2,
            "total": 7,
        }

        print("\n========== STEP 2 ==========")

        research = self.research_agent.get_research(idea)

        print("Research DONE")

        yield "research", research

        # STEP 3
        yield "progress", {
            "message": "Searching Patent Database...",
            "step": 3,
            "total": 7,
        }

        print("\n========== STEP 3 ==========")

        patents = self.patent_agent.search_patents(idea)

        print("Patent Search DONE")

        yield "patents", patents

        # STEP 4
        yield "progress", {
            "message": "Calculating Novelty...",
            "step": 4,
            "total": 7,
        }

        print("\n========== STEP 4 ==========")

        novelty = self.novelty_agent.calculate_novelty(idea)

        print("Novelty DONE")

        yield "novelty", novelty

        # STEP 5
        yield "progress", {
            "message": "Generating Patent Draft...",
            "step": 5,
            "total": 7,
        }

        print("\n========== STEP 5 ==========")
        print("ABOUT TO CALL PatentDraftAgent")

        draft = self.patent_draft_agent.generate_draft(
            idea,
            innovation,
            novelty,
        )

        print("RETURNED FROM PatentDraftAgent")

        yield "draft", draft

        # STEP 6
        yield "progress", {
            "message": "Analyzing Claims...",
            "step": 6,
            "total": 7,
        }

        print("\n========== STEP 6 ==========")
        print("ABOUT TO CALL ClaimAnalysisAgent")

        claims_analysis = self.claim_analysis_agent.analyze_claims(
            draft.get("claims", []),
            idea,
            novelty.get("rag_sources", []),
        )

        print("RETURNED FROM ClaimAnalysisAgent")

        yield "claims", claims_analysis

        # STEP 7
        yield "progress", {
            "message": "Generating Final Report...",
            "step": 7,
            "total": 7,
        }

        print("\n========== STEP 7 ==========")
        print("ABOUT TO CALL ReportAgent")

        report = self.report_agent.generate_report(
            innovation,
            research,
            patents,
            novelty,
            draft,
            claims_analysis,
        )

        print("RETURNED FROM ReportAgent")

        elapsed = time.time() - start_time

        report["execution_time"] = round(elapsed, 2)

        report["cost"] = self._log_cost(
            idea,
            elapsed,
        )

        try:

            self.idea_service.save_idea(
                idea,
                innovation.get("domain", "Unknown"),
                innovation.get("score", 0),
                full_report=report,
            )

            print("Database Save DONE")

        except Exception as e:

            logger.error(f"Database save failed: {e}")

        print("\n========== STREAM COMPLETED ==========\n")

        yield "done", report