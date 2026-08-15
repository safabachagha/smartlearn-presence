"""
Modèle SQLAlchemy : CLASSES
Table du Module 6 — Organisation pédagogique.

Colonnes :
  - id         : UUID PK
  - name       : nom de la classe (ex: "L3 Informatique A")
  - level      : niveau pédagogique (ex: "L3", "M1")
  - teacher_id : enseignant responsable (FK → users.id)
  - created_at : horodatage de création
"""

import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base


class Class_(Base):
    """
    Table CLASSES — Groupes d'étudiants gérés par un enseignant.
    Un enseignant peut gérer plusieurs classes.
    """
    __tablename__ = "classes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    name = Column(String(255), nullable=False)
    level = Column(String(50), nullable=True)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, server_default=text("now()"))

    # Relations ORM
    teacher = relationship("User", back_populates="classes_taught", foreign_keys=[teacher_id])
    students = relationship("User", back_populates="student_class", foreign_keys="User.class_id")
    courses = relationship("Course", back_populates="class_", cascade="all, delete-orphan")
