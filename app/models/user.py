from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

class UserDB(BaseModel):
    id: int
    name: str
    email: EmailStr
    password_hash: str
    role: str
    avatar_url: Optional[str] = None
    is_active: bool = True
    is_email_verified: bool = False
    created_at: datetime
    updated_at: datetime
