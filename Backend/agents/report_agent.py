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

        innovation_score = innovation.get("score", 70)
        novelty_score = novelty.get("novelty_score", 70)

        overall_score = round(
            innovation_score * 0.45 +
            novelty_score * 0.55
        )

        # Verdict
        if overall_score >= 85:
            verdict = "Excellent"
        elif overall_score >= 70:
            verdict = "Proceed"
        elif overall_score >= 55:
            verdict = "Proceed with Caution"
        else:
            verdict = "Needs Improvement"

        # Strengths
        strengths = []

        if innovation_score >= 70:
            strengths.append("Strong innovation potential")

        if novelty_score >= 70:
            strengths.append("Good patent novelty")

        if patents.get("freedom_to_operate"):
            strengths.append("Freedom to operate appears favorable")

        if not strengths:
            strengths.append("Potential commercial opportunity")

        # Risks
        risks = []

        if novelty_score < 60:
            risks.append("Existing prior art may affect patentability")

        if patents.get("similar_patents"):
            risks.append("Similar patents exist in the market")

        if not risks:
            risks.append("Prototype validation is recommended")

        summary = {
            "executive_summary":
                (
                    f"The proposed idea demonstrates "
                    f"{innovation.get('innovation_potential','moderate').lower()} "
                    f"innovation with a novelty score of "
                    f"{novelty_score}. Overall patentability appears "
                    f"{novelty.get('patentability','moderate').lower()}."
                ),

            "overall_score": overall_score,

            "verdict": verdict,

            "top_strengths": strengths,

            "top_risks": risks,

            "next_steps": [
                "Develop a working prototype",
                "Perform detailed patent filing preparation",
                "Consult a registered patent attorney"
            ],

            "time_to_patent": "8-12 months",

            "investment_readiness":
                "Ready for Prototype"
                if overall_score >= 70
                else "Needs Development"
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