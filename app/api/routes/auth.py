from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from app.schemas.auth import (
    UserLogin, ForgotPasswordRequest, VerifyOTPRequest, ResetPasswordRequest
)
from app.schemas.user import UserCreate
from app.api.deps import get_db
from app.services.auth_service import AuthService
from app.db.database import supabase
import uuid

router = APIRouter()

@router.post("/upload-resume")
async def upload_resume(file: UploadFile = File(...)):
    """
    Upload a resume file (PDF/DOC) to Supabase Storage and return the public URL.
    """
    allowed_extensions = ["pdf", "doc", "docx"]
    file_ext = file.filename.split(".")[-1].lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Invalid file format. Only PDF and DOC are allowed.")
    
    # 5MB size limit
    MAX_SIZE = 5 * 1024 * 1024
    content = await file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 5MB limit.")
    
    file_path = f"resumes/{uuid.uuid4()}.{file_ext}"
    try:
        # Upload to 'educator-resumes' bucket
        supabase.storage.from_("educator-resumes").upload(
            path=file_path,
            file=content,
            file_options={"content-type": file.content_type}
        )
        # Get public URL
        url_res = supabase.storage.from_("educator-resumes").get_public_url(file_path)
        return {"url": url_res}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.post("/register")
def register_user(user: UserCreate, db = Depends(get_db)):
    return AuthService.register(db, user)

@router.post("/verify-registration")
def verify_registration(request: VerifyOTPRequest, db = Depends(get_db)):
    return AuthService.verify_registration(db, request)

@router.post("/login")
def login_user(user: UserLogin, db = Depends(get_db)):
    return AuthService.login(db, user)

@router.post("/forgot-password")
def forgot_password(request: ForgotPasswordRequest, db = Depends(get_db)):
    return AuthService.forgot_password(db, request)

@router.post("/verify-otp")
def verify_otp(request: VerifyOTPRequest, db = Depends(get_db)):
    return AuthService.verify_otp(db, request)

@router.post("/reset-password")
def reset_password(request: ResetPasswordRequest, db = Depends(get_db)):
    return AuthService.reset_password(db, request)

@router.get("/categories")
def get_categories(db = Depends(get_db)):
    return AuthService.get_active_categories(db)
