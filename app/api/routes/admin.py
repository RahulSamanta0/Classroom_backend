from fastapi import APIRouter, Depends, Query
from app.api.deps import get_db, get_admin_user
from app.services.admin_service import AdminService
from app.schemas.course import CourseCreate
from typing import Optional, List

router = APIRouter()

@router.get("/teachers")
def get_teachers(
    status: Optional[str] = Query(None, description="Filter by approval status: all, approved, pending, rejected"),
    db = Depends(get_db)
):
    """
    Fetch teachers based on approval status.
    If status is 'all' or None, returns all teachers.
    """
    return AdminService.get_teachers(db, status)

@router.get("/students")
def get_students(db = Depends(get_db)):
    """
    Fetch all students.
    """
    return AdminService.get_students(db)

@router.put("/teachers/{teacher_id}/status")
def update_teacher_status(
    teacher_id: int,
    status: str,
    db = Depends(get_db),
    admin_user: dict = Depends(get_admin_user)
):
    """
    Approve or reject a teacher.
    """
    admin_id = admin_user["id"]
    return AdminService.update_teacher_status(db, teacher_id, status, admin_id)

@router.get("/students")
def get_students(
    db = Depends(get_db)
):
    """
    Fetch all registered students.
    """
    return AdminService.get_students(db)

@router.get("/courses")
def get_courses(
    db = Depends(get_db),
    admin_user: dict = Depends(get_admin_user)
):
    """
    Fetch all courses for admin.
    """
    return AdminService.get_courses(db)

@router.post("/courses", status_code=201)
def create_course(
    course: CourseCreate,
    db = Depends(get_db),
    admin_user: dict = Depends(get_admin_user)
):
    """
    Create a new course. Only accessible by admins.
    """
    admin_id = admin_user["id"]
    return AdminService.create_course(db, course, admin_id)

@router.put("/courses/{course_id}/publish")
def update_course_publish_status(
    course_id: int,
    is_published: bool,
    db = Depends(get_db),
    admin_user: dict = Depends(get_admin_user)
):
    """
    Toggle course publish status. Only accessible by admins.
    """
    return AdminService.update_course_publish_status(db, course_id, is_published)

@router.get("/courses/{course_id}/teachers")
def get_course_teachers(
    course_id: int,
    db = Depends(get_db),
    admin_user: dict = Depends(get_admin_user)
):
    """
    Fetch all teacher IDs assigned to a course.
    """
    return AdminService.get_course_teachers(db, course_id)

@router.post("/courses/{course_id}/teachers/{teacher_id}")
def assign_teacher_to_course(
    course_id: int,
    teacher_id: int,
    db = Depends(get_db),
    admin_user: dict = Depends(get_admin_user)
):
    """
    Assign a teacher to a course.
    """
    return AdminService.assign_teacher_to_course(db, course_id, teacher_id, admin_user["id"])

@router.delete("/courses/{course_id}/teachers/{teacher_id}")
def unassign_teacher_from_course(
    course_id: int,
    teacher_id: int,
    db = Depends(get_db),
    admin_user: dict = Depends(get_admin_user)
):
    """
    Unassign a teacher from a course.
    """
    return AdminService.unassign_teacher_from_course(db, course_id, teacher_id)
