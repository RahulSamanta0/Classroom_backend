from fastapi import HTTPException
import logging
from app.schemas.course import CourseCreate

logger = logging.getLogger("uvicorn.error")

class AdminService:
    @staticmethod
    def get_teachers(db, status: str = None):
        try:
            query = db.table("users").select("*").eq("role", "educator")
            
            if status and status.lower() != "all":
                query = query.eq("approval_status", status.lower())
            
            res = query.order("created_at", desc=True).execute()
            
            # Convert 'educator' back to 'teacher' for frontend consistency if needed
            # and format the response
            teachers = []
            for user in res.data:
                user_copy = user.copy()
                if user_copy.get("role") == "educator":
                    user_copy["role"] = "teacher"
                teachers.append(user_copy)
                
            return teachers
        except Exception as e:
            logger.error(f"GET_TEACHERS ERROR: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch teachers: {str(e)}")

    @staticmethod
    def get_students(db):
        try:
            res = db.table("users").select("*").eq("role", "student").order("created_at", desc=True).execute()
            return res.data
        except Exception as e:
            logger.error(f"GET_STUDENTS ERROR: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch students: {str(e)}")

    @staticmethod
    def update_teacher_status(db, teacher_id: int, status: str, admin_id: int):
        try:
            update_data = {
                "approval_status": status,
                "approved_by": admin_id
            }
            res = db.table("users").update(update_data).eq("id", teacher_id).eq("role", "educator").execute()
            if not res.data:
                raise HTTPException(status_code=404, detail="Teacher not found")
            return {"status": "success", "message": f"Teacher status updated to {status}"}
        except Exception as e:
            logger.error(f"UPDATE_TEACHER_STATUS ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=str(e))

    @staticmethod
    def get_students(db):
        try:
            res = db.table("users").select("*").eq("role", "student").order("created_at", desc=True).execute()
            return res.data
        except Exception as e:
            logger.error(f"GET_STUDENTS ERROR: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch students: {str(e)}")

    @staticmethod
    def get_courses(db):
        try:
            res = db.table("courses").select("*").order("created_at", desc=True).execute()
            return res.data
        except Exception as e:
            logger.error(f"GET_COURSES ERROR: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch courses: {str(e)}")

    @staticmethod
    def create_course(db, course_data: CourseCreate, admin_id: int):
        try:
            insert_data = course_data.model_dump()
            
            res = db.table("courses").insert(insert_data).execute()
            if not res.data:
                raise HTTPException(status_code=500, detail="Failed to create course")
            
            return res.data[0]
        except Exception as e:
            logger.error(f"CREATE_COURSE ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Failed to create course: {str(e)}")

    @staticmethod
    def update_course_publish_status(db, course_id: int, is_published: bool):
        try:
            res = db.table("courses").update({"is_published": is_published}).eq("id", course_id).execute()
            if not res.data:
                raise HTTPException(status_code=404, detail="Course not found")
            return {"status": "success", "is_published": is_published}
        except Exception as e:
            logger.error(f"UPDATE_COURSE_PUBLISH ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Failed to update course status: {str(e)}")

    @staticmethod
    def get_course_teachers(db, course_id: int):
        try:
            res = db.table("course_educators").select("educator_id").eq("course_id", course_id).execute()
            return [record["educator_id"] for record in res.data]
        except Exception as e:
            logger.error(f"GET_COURSE_TEACHERS ERROR: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch course teachers: {str(e)}")

    @staticmethod
    def assign_teacher_to_course(db, course_id: int, teacher_id: int, admin_id: int):
        try:
            existing = db.table("course_educators").select("*").eq("course_id", course_id).eq("educator_id", teacher_id).execute()
            if existing.data:
                raise HTTPException(status_code=400, detail="Teacher is already assigned to this course")
            
            insert_data = {
                "course_id": course_id,
                "educator_id": teacher_id,
                "assigned_by": admin_id
            }
            res = db.table("course_educators").insert(insert_data).execute()
            if not res.data:
                raise HTTPException(status_code=500, detail="Failed to assign teacher")
            return res.data[0]
        except Exception as e:
            logger.error(f"ASSIGN_TEACHER ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Failed to assign teacher: {str(e)}")

    @staticmethod
    def unassign_teacher_from_course(db, course_id: int, teacher_id: int):
        try:
            res = db.table("course_educators").delete().eq("course_id", course_id).eq("educator_id", teacher_id).execute()
            return {"status": "success", "message": "Teacher unassigned from course"}
        except Exception as e:
            logger.error(f"UNASSIGN_TEACHER ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Failed to unassign teacher: {str(e)}")
