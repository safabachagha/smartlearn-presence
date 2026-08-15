import csv
import io
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Dict, Any, Optional

from backend.models.user import User
from backend.models.class_ import Class_
from backend.models.course import Course
from backend.models.session import Session as SessionModel
from backend.config.security import hash_password


def get_admin_stats(db: Session) -> Dict[str, int]:
    """Calcule les métriques globales du système."""
    return {
        "total_students": db.query(User).filter(User.role == "student").count(),
        "total_teachers": db.query(User).filter(User.role == "teacher").count(),
        "total_classes": db.query(Class_).count(),
        "total_courses": db.query(Course).count(),
        "total_sessions": db.query(SessionModel).count(),
        "active_sessions": db.query(SessionModel).filter(SessionModel.status == "active").count(),
    }


def bulk_import_students_csv(
    db: Session,
    csv_bytes: bytes,
    target_class_id: Optional[UUID] = None
) -> Dict[str, Any]:
    """
    Importe massivement des étudiants depuis un fichier CSV.
    Format du CSV attendu : full_name, email, password (optionnel, défaut 'Etudiant123!')
    """
    text_content = csv_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text_content))

    success_count = 0
    skipped_count = 0
    error_count = 0
    imported_names = []
    errors = []

    for row in reader:
        # Normaliser les clés (minuscules et sans espaces)
        norm_row = {k.strip().lower(): v.strip() for k, v in row.items() if k}

        full_name = norm_row.get("full_name") or norm_row.get("nom") or norm_row.get("nom_complet") or norm_row.get("name")
        email = norm_row.get("email") or norm_row.get("mail")
        password = norm_row.get("password") or norm_row.get("mot_de_passe") or "Etudiant123!"

        if not email or not full_name:
            error_count += 1
            errors.append(f"Ligne invalide (email ou nom manquant) : {row}")
            continue

        # Vérifier si l'étudiant existe déjà
        existing = db.query(User).filter(User.email.ilike(email)).first()
        if existing:
            # S'il existe déjà, on met à jour sa classe si spécifiée
            if target_class_id:
                existing.class_id = target_class_id
                db.commit()
                success_count += 1
                imported_names.append(f"{existing.full_name} (Classe mise à jour)")
            else:
                skipped_count += 1
            continue

        # Créer le nouvel étudiant
        new_student = User(
            email=email,
            full_name=full_name,
            hashed_password=hash_password(password),
            role="student",
            is_active=True,
            consent_given=False,
            class_id=target_class_id
        )
        db.add(new_student)
        db.commit()

        success_count += 1
        imported_names.append(full_name)

    return {
        "success_count": success_count,
        "skipped_count": skipped_count,
        "error_count": error_count,
        "imported_students": imported_names,
        "errors": errors,
    }
