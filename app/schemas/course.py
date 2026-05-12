from pydantic import BaseModel, Field
from typing import Optional

class CourseCreate(BaseModel):
    title: str = Field(..., description="The title of the course")
    description: str = Field(..., description="Detailed description of the course")
    category: str = Field(..., description="Category of the course (e.g., Programming, Design)")
    thumbnail_url: Optional[str] = Field(None, description="URL for the course thumbnail")
    is_published: bool = Field(False, description="Whether the course is published or not")
