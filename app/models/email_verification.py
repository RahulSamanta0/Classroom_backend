from pydantic import BaseModel, EmailStr
from datetime import datetime

class EmailVerification(BaseModel):
    email: EmailStr
    otp: str
    created_at: datetime
