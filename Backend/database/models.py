from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, Integer, String, Text


class Base(DeclarativeBase):
    pass


class Idea(Base):

    __tablename__ = "ideas"

    id = Column(Integer, primary_key=True)
    idea_name = Column(String(500))
    domain = Column(String(200))
    innovation_score = Column(String(100))
    full_report = Column(Text, nullable=True)