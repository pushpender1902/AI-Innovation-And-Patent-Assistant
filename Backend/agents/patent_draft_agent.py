import json
from services.llm_service import chat


class PatentDraftAgent:

    def generate_draft(self, idea, innovation_data=None, novelty_data=None):
        domain = (innovation_data or {}).get("domain", "Technology")
        key_innovations = (innovation_data or {}).get("key_innovations", [])
        differentiators = (novelty_data or {}).get("differentiators", [])

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a sharp patent attorney who writes tight, strong applications. "
                    "Claims must be broad enough to protect the invention but specific enough to hold up. "
                    "Abstract and descriptions should be clear to a technical reader — no unnecessary legalese. "
                    "Background should explain the real-world problem in plain terms first, then the legal framing. "
                    "Return ONLY valid JSON — no extra text."
                ),
            },
            {
                "role": "user",
                "content": f"""Draft a patent application for: "{idea}"

Domain: {domain}
Key innovations: {", ".join(key_innovations)}
Novel aspects: {", ".join(differentiators)}

Return ONLY this JSON:
{{
  "title": "<formal patent title>",
  "abstract": "<150-200 word professional abstract>",
  "technical_field": "<technical field statement>",
  "background": "<background of the invention — 2-3 sentences on the problem being solved>",
  "summary": "<brief summary of the invention>",
  "claims": [
    "<Independent claim 1: broadest independent claim covering the core method/system>",
    "<Dependent claim 2: specific implementation detail>",
    "<Dependent claim 3: apparatus/system claim>",
    "<Dependent claim 4: additional feature claim>"
  ],
  "detailed_description": "<detailed description of preferred embodiment — 3-4 sentences>",
  "advantages": ["<advantage 1>", "<advantage 2>", "<advantage 3>"]
}}""",
            },
        ]

        try:
            raw = chat(messages, temperature=0.4, max_tokens=1500, strong=True)
            start, end = raw.find("{"), raw.rfind("}") + 1
            if start != -1 and end > start:
                return json.loads(raw[start:end])
        except Exception as e:
            print(f"PatentDraftAgent error: {e}")

        return {
            "title": f"System and Method for {idea}",
            "abstract": f"A novel system and method relating to {idea}.",
            "technical_field": domain,
            "background": "Existing solutions are inadequate.",
            "summary": f"The invention provides an improved approach to {idea}.",
            "claims": [
                "Claim 1: A system comprising...",
                "Claim 2: The system of claim 1 wherein...",
                "Claim 3: A method comprising...",
                "Claim 4: The method of claim 3 further comprising...",
            ],
            "detailed_description": f"The preferred embodiment of {idea} is described herein.",
            "advantages": ["Improved efficiency", "Novel approach", "Scalable architecture"],
        }
