from pydantic import BaseModel, EmailStr
from typing import Optional

class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str  # Frontend sends 'password'
    role: str = "student"
    approved_by: Optional[int] = None
    teacher_data: Optional[dict] = None

class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    avatar_url: Optional[str] = None
    is_active: bool
    is_email_verified: bool
