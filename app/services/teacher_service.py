from fastapi import HTTPException
import logging

logger = logging.getLogger("uvicorn.error")

class TeacherService:
    @staticmethod
    def get_assigned_courses(db, teacher_id: int):
        try:
            # Query the course_educators table to get course IDs
            res = db.table("course_educators").select("course_id").eq("educator_id", teacher_id).execute()
            course_ids = [record["course_id"] for record in res.data]

            if not course_ids:
                return []

            # Fetch the actual course details
            courses_res = db.table("courses").select("*").in_("id", course_ids).execute()
            return courses_res.data
        except Exception as e:
            logger.error(f"GET_ASSIGNED_COURSES ERROR: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch assigned courses: {str(e)}")
