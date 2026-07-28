from database.db import SessionLocal
from database.models import Idea

db = SessionLocal()

idea = Idea(
    idea_name="AI Smart Traffic System",
    domain="Artificial Intelligence",
    innovation_score="85"
)

db.add(idea)
db.commit()

print("Data Inserted")