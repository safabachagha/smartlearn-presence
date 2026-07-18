from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.config.database import get_db
from backend.auth.dependencies import get_current_student, get_current_teacher
from backend.models.user import User
from backend.models.attendance import Attendance
from backend.attendance.schemas import AttendanceResponse

router = APIRouter(prefix="/attendance", tags=["Présences"])


@router.get("/me", response_model=list[AttendanceResponse])
def get_my_attendance_history(
    db: Session = Depends(get_db),
    current_student: User = Depends(get_current_student)
):
    """
    [ÉTUDIANT] Consulte l'historique complet de ses présences validées par reconnaissance faciale.
    Les enregistrements sont triés du plus récent au plus ancien.
    """
    return (
        db.query(Attendance)
        .filter(Attendance.student_id == current_student.id)
        .order_by(Attendance.detected_at.desc())
        .all()
    )


@router.get("/session/{session_id}", response_model=list[AttendanceResponse])
def get_session_attendance(
    session_id: str,
    db: Session = Depends(get_db),
    current_teacher: User = Depends(get_current_teacher)
):
    """
    [ENSEIGNANT] Récupère la liste de tous les étudiants présents dans une séance donnée.
    Permet à l'enseignant de voir qui était présent et avec quel score de reconnaissance.
    """
    return (
        db.query(Attendance)
        .filter(Attendance.session_id == session_id)
        .order_by(Attendance.detected_at.desc())
        .all()
    )
