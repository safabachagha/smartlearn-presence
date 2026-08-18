from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from uuid import UUID
from datetime import datetime
from typing import List, Optional
from backend.models.claim import AttendanceClaim
from backend.models.session import Session as SessionModel
from backend.models.attendance import Attendance
from backend.models.user import User
from backend.notifications.crud import create_notification

def create_claim(
    db: Session,
    sender_id: UUID,
    recipient_role: str,
    claim_type: str,
    description: str,
    recipient_id: Optional[UUID] = None,
    session_id: Optional[UUID] = None,
    title: Optional[str] = None
) -> AttendanceClaim:
    sender = db.query(User).filter(User.id == sender_id).first()
    student_id = sender_id if (sender and sender.role == "student") else None

    # Si adressé à un prof sans recipient_id explicite mais avec session_id, déduire le prof
    if recipient_role == "teacher" and session_id and not recipient_id:
        sess = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if sess and sess.teacher_id:
            recipient_id = sess.teacher_id

    claim = AttendanceClaim(
        sender_id=sender_id,
        student_id=student_id,
        recipient_role=recipient_role,
        recipient_id=recipient_id,
        session_id=session_id,
        title=title,
        claim_type=claim_type,
        description=description,
        status="pending"
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)

    # ─── Envoi des notifications automatiques ciblées ────────────────────────
    sender_name = sender.full_name if sender else "Un utilisateur"
    # Traduction du type de réclamation en français pour les notifications
    CLAIM_TYPE_FR = {
        "camera_failure":      "Panne caméra / Reconnaissance",
        "network_issue":       "Problème réseau / Déconnexion",
        "unjustified_absence": "Absence contestée / Justificatif",
        "administrative":      "Demande Administrative / Scolarité",
        "technical":           "Matériel / Problème Technique",
        "other":               "Autre motif",
    }
    claim_type_fr = CLAIM_TYPE_FR.get(claim_type, claim_type)
    notif_title = f"Nouvelle réclamation ({claim_type_fr})" if not title else f"Réclamation : {title}"
    notif_msg = f"{sender_name} vous a envoyé une réclamation."

    if recipient_id:
        create_notification(
            db=db,
            user_id=recipient_id,
            title=notif_title,
            message=notif_msg,
            type="warning",
            link="/reclamations"
        )
    elif recipient_role == "admin":
        admins = db.query(User).filter(User.role == "admin").all()
        for adm in admins:
            create_notification(
                db=db,
                user_id=adm.id,
                title=f"[Admin] {notif_title}",
                message=f"{sender_name} a soumis une requête à l'administration.",
                type="warning",
                link="/reclamations"
            )
    elif recipient_role == "teacher":
        teachers = db.query(User).filter(User.role == "teacher").all()
        for t in teachers:
            create_notification(
                db=db,
                user_id=t.id,
                title=notif_title,
                message=notif_msg,
                type="warning",
                link="/reclamations"
            )
    elif recipient_role == "student":
        students = db.query(User).filter(User.role == "student").all()
        for s in students:
            create_notification(
                db=db,
                user_id=s.id,
                title=notif_title,
                message=notif_msg,
                type="warning",
                link="/reclamations"
            )

    return claim


def get_user_claims(db: Session, user: User) -> List[AttendanceClaim]:
    """
    Récupère l'historique STRICTEMENT sécurisé et isolé pour l'utilisateur connecté :
      - Étudiant : réclamations émises par lui ou reçues par lui
      - Enseignant : réclamations reçues de ses étudiants (sur ses séances ou direct) + réclamations émises par lui
      - Admin : réclamations adressées à l'administration + réclamations émises par l'admin
    """
    query = db.query(AttendanceClaim).options(
        joinedload(AttendanceClaim.session),
        joinedload(AttendanceClaim.sender),
        joinedload(AttendanceClaim.recipient)
    )

    if user.role == "student":
        query = query.filter(
            or_(
                AttendanceClaim.sender_id == user.id,
                AttendanceClaim.student_id == user.id,
                AttendanceClaim.recipient_id == user.id,
                AttendanceClaim.recipient_role == "student"
            )
        )
    elif user.role == "teacher":
        # Sessions de cet enseignant
        teacher_session_ids = [s.id for s in db.query(SessionModel.id).filter(SessionModel.teacher_id == user.id).all()]
        query = query.filter(
            or_(
                AttendanceClaim.sender_id == user.id,
                AttendanceClaim.recipient_id == user.id,
                AttendanceClaim.recipient_role == "teacher",
                AttendanceClaim.session_id.in_(teacher_session_ids) if teacher_session_ids else False
            )
        )
    elif user.role == "admin":
        query = query.filter(
            or_(
                AttendanceClaim.recipient_role == "admin",
                AttendanceClaim.recipient_id == user.id,
                AttendanceClaim.sender_id == user.id
            )
        )

    return query.order_by(AttendanceClaim.created_at.desc()).all()


def resolve_claim(
    db: Session,
    claim_id: UUID,
    action: str,  # "approve" ou "reject"
    teacher_note: Optional[str] = None
) -> Optional[AttendanceClaim]:
    claim = db.query(AttendanceClaim).filter(AttendanceClaim.id == claim_id).first()
    if not claim:
        return None

    claim.status = "approved" if action == "approve" else "rejected"
    claim.teacher_note = teacher_note
    claim.resolved_at = datetime.utcnow()

    # Si approuvée et liée à une séance : régulariser la présence
    if action == "approve" and claim.session_id and claim.student_id:
        existing_att = (
            db.query(Attendance)
            .filter(Attendance.session_id == claim.session_id, Attendance.student_id == claim.student_id)
            .first()
        )
        if not existing_att:
            new_att = Attendance(
                session_id=claim.session_id,
                student_id=claim.student_id,
                presence_rate=1.0,
                recognition_score=None,
                snapshot_url=None
            )
            db.add(new_att)
        else:
            existing_att.presence_rate = 1.0
            db.add(existing_att)

    # Notification de décision à l'émetteur
    if claim.sender_id:
        status_fr = "approuvée (validée)" if action == "approve" else "rejetée"
        create_notification(
            db=db,
            user_id=claim.sender_id,
            title=f"Réclamation {status_fr}",
            message=f"Votre réclamation a été {status_fr}." + (f" Note : {teacher_note}" if teacher_note else ""),
            type="success" if action == "approve" else "error",
            link="/reclamations"
        )

    db.commit()
    db.refresh(claim)
    return claim
