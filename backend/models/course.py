"""
Modèle SQLAlchemy : COURSES
Table du Module 6 — Organisation pédagogique.

Colonnes :
  - id          : UUID PK
  - title       : titre du cours (ex: "Machine Learning Avancé")
  - description : description du contenu du cours
  - class_id    : classe concernée (FK → classes.id)
  - created_at  : horodatage de création
"""

import uuid
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base


class Course(Base):
    """
    Table COURSES — Matières/Cours rattachés à une classe.
    Un cours peut avoir plusieurs séances.
    """
    __tablename__ = "courses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    class_id = Column(UUID(as_uuid=True), ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime, server_default=text("now()"))

    # Relations ORM
    class_ = relationship("Class_", back_populates="courses")
    teacher = relationship("User", back_populates="courses_taught", foreign_keys=[teacher_id])
    sessions = relationship("Session", back_populates="course")
