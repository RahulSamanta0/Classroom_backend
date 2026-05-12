from fastapi import APIRouter, Depends
from app.api.deps import get_db, get_teacher_user
from app.services.teacher_service import TeacherService

router = APIRouter()

@router.get("/courses")
def get_my_assigned_courses(
    db = Depends(get_db),
    teacher_user: dict = Depends(get_teacher_user)
):
    """
    Fetch all courses assigned to the currently logged-in teacher.
    """
    teacher_id = teacher_user["id"]
    return TeacherService.get_assigned_courses(db, teacher_id)
