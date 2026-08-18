import uuid
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from backend.config.database import Base

class User(Base):
    """
    Modèle SQLAlchemy représentant la table 'users'.
    Gère les profils des enseignants et des étudiants.
    """
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=text("gen_random_uuid()"))
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False) # 'admin', 'teacher' ou 'student'
    is_active = Column(Boolean, default=True)
    consent_given = Column(Boolean, default=False) # Consentement RGPD pour les étudiants
    reset_token = Column(String(255), nullable=True) # Token pour réinitialiser le mot de passe
    reset_token_expires_at = Column(DateTime, nullable=True) # Expiration du token (30 min)
    photo_url = Column(String(255), nullable=True) # URL vers la photo de profil

    # Champs RGPD étendus
    consent_granted_at = Column(DateTime, nullable=True)   # Date d'acceptation du consentement
    consent_revoked_at = Column(DateTime, nullable=True)   # Date de révocation du consentement

    # Appartenance à une classe (étudiants seulement — NULL pour les enseignants/admins)
    class_id = Column(UUID(as_uuid=True), ForeignKey("classes.id", ondelete="SET NULL"), nullable=True, index=True)

    created_at = Column(DateTime, server_default=text("now()"))

    # Relations ORM
    # Relation 1 -> 0..1 avec face_embeddings (un étudiant peut enregistrer son visage s'il consent)
    face_embedding = relationship("FaceEmbedding", back_populates="user", uselist=False, cascade="all, delete-orphan")

    # Relation 1 -> 0..* avec sessions (cours gérés par les enseignants)
    sessions = relationship("Session", back_populates="teacher", foreign_keys="Session.teacher_id")

    # Relation enseignant -> classes qu'il gère
    classes_taught = relationship("Class_", back_populates="teacher", foreign_keys="Class_.teacher_id")

    # Relation enseignant -> cours qu'il enseigne
    courses_taught = relationship("Course", back_populates="teacher", foreign_keys="Course.teacher_id")

    # Relation étudiant -> classe à laquelle il appartient
    student_class = relationship("Class_", back_populates="students", foreign_keys=[class_id])
