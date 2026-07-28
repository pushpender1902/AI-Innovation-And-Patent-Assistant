import json
from database.db import SessionLocal
from database.models import Idea


class IdeaService:

    def save_idea(self, idea_name, domain, innovation_score, full_report=None):
        db = SessionLocal()
        try:
            idea = Idea(
                idea_name=idea_name,
                domain=domain,
                innovation_score=innovation_score,
                full_report=json.dumps(full_report) if full_report else None,
            )
            db.add(idea)
            db.commit()
        finally:
            db.close()