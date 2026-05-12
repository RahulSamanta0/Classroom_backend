from fastapi import HTTPException
from app.schemas.user import UserCreate
from app.schemas.auth import (
    UserLogin, ForgotPasswordRequest, VerifyOTPRequest, ResetPasswordRequest
)
from app.core.security import get_password_hash, verify_password, create_access_token
from app.services.email_service import send_otp_email
import random
import logging
from datetime import datetime, timedelta

# Set up logging to help see errors in the terminal
logger = logging.getLogger("uvicorn.error")

class AuthService:
    @staticmethod
    def _manage_otp_and_limit(db, email, purpose, user_id=None):
        """
        Helper to manage OTP rate limiting and row lifecycle.
        It updates the same row if requested on the same day, incrementing 'attempts'.
        Returns the generated OTP.
        """
        now = datetime.utcnow()
        # Define the start of today to group attempts by calendar day
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        
        # 1. Find if a record exists for this email and purpose created today
        res = db.table("email_verifications")\
                .select("*")\
                .eq("email", str(email))\
                .eq("purpose", purpose)\
                .gte("created_at", today_start)\
                .order("created_at", desc=True)\
                .limit(1)\
                .execute()
        
        otp = f"{random.randint(1000, 9999)}"
        expires_at = (now + timedelta(minutes=10)).isoformat()
        
        if res.data:
            record = res.data[0]
            attempts = record.get("attempts", 0)
            
            if attempts >= 3:
                raise HTTPException(
                    status_code=429, 
                    detail=f"Daily limit reached. You can only request 3 verification codes per day for {purpose}."
                )
            
            # Update existing row: increment attempts and set new OTP/expiry
            update_data = {
                "otp": otp,
                "expires_at": expires_at,
                "attempts": attempts + 1,
                "is_used": False
            }
            db.table("email_verifications").update(update_data).eq("id", record["id"]).execute()
        else:
            # Create a brand new row for this day
            insert_data = {
                "user_id": user_id,
                "email": str(email),
                "otp": otp,
                "purpose": purpose,
                "expires_at": expires_at,
                "attempts": 1,
                "is_used": False
            }
            db.table("email_verifications").insert(insert_data).execute()
            
        return otp

    @staticmethod
    def register(db, user: UserCreate):
        try:
            # 1. Check if user already exists
            existing_user_res = db.table("users").select("*").eq("email", str(user.email)).execute()
            user_id = None
            
            db_role = "educator" if user.role == "teacher" else user.role

            if existing_user_res.data:
                db_user = existing_user_res.data[0]
                if db_user.get("is_email_verified"):
                    raise HTTPException(status_code=400, detail="Email already registered. Please login instead.")
                user_id = db_user["id"]
                db_role = db_user["role"]
            else:
                # 2. Create User record (unverified, except for admins)
                hashed_password = get_password_hash(user.password)
                
                # Auto-approve students and admins, leave others as pending
                approval_status = "approved" if db_role in ["student", "admin"] else "pending"
                is_email_verified = True if db_role == "admin" else False
                approved_by = None

                # If admin is creating the account, auto-approve them
                if getattr(user, 'approved_by', None) is not None:
                    approval_status = "approved"
                    approved_by = user.approved_by

                user_data = {
                    "name": user.name,
                    "email": str(user.email),
                    "password_hash": hashed_password,
                    "role": db_role,
                    "is_active": True,
                    "is_email_verified": is_email_verified,
                    "approval_status": approval_status,
                    "rejection_reason": None,
                    "approved_by": approved_by
                }
                res = db.table("users").insert(user_data).execute()
                if not res.data:
                    raise HTTPException(status_code=500, detail="Failed to create user record")
                user_id = res.data[0]["id"]

            if db_role == "admin":
                return {"status": "success", "message": "Admin account created and verified successfully.", "email": str(user.email)}

            # 2.5 If teacher, save additional data to educator_profiles
            if db_role == "educator" and user.teacher_data:
                td = user.teacher_data
                profile_data = {
                    "educator_id": user_id,
                    "bio": td.get("bio"),
                    "qualification": td.get("qualification"),
                    "linkedin_url": td.get("linkedin_url"),
                    "resume_url": td.get("resume") # Support 'resume' field from frontend
                }
                
                # Handle expertise/categories
                expertise = td.get("expertise", [])
                if expertise and isinstance(expertise, list) and len(expertise) > 0:
                    # Map the first category from expertise array to category_id
                    profile_data["category_id"] = expertise[0].get("category_id")

                # Check if profile already exists (for unverified users re-registering)
                existing_profile = db.table("educator_profiles").select("educator_id").eq("educator_id", user_id).execute()
                if existing_profile.data:
                    db.table("educator_profiles").update(profile_data).eq("educator_id", user_id).execute()
                else:
                    db.table("educator_profiles").insert(profile_data).execute()

            # 3. Manage OTP and Rate Limit (increments attempts in same row if same day)
            otp = AuthService._manage_otp_and_limit(db, user.email, "register", user_id)

            # 4. Send Email
            send_otp_email(str(user.email), otp, purpose="register")
            
            return {"status": "success", "message": "Verification code sent to email", "email": str(user.email)}
            
        except Exception as e:
            logger.error(f"REGISTER ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Server error during registration: {str(e)}")

    @staticmethod
    def verify_registration(db, request: VerifyOTPRequest):
        try:
            # 1. Find the latest unused OTP for this email
            # We order by created_at desc to get the most recent one
            res = db.table("email_verifications")\
                    .select("*")\
                    .eq("email", str(request.email))\
                    .eq("otp", str(request.otp))\
                    .eq("is_used", False)\
                    .eq("purpose", "register")\
                    .order("created_at", desc=True)\
                    .limit(1)\
                    .execute()

            if not res.data:
                raise HTTPException(status_code=400, detail="Invalid verification code")

            # 2. Check if expired
            expires_at = datetime.fromisoformat(res.data[0]["expires_at"].replace("Z", "+00:00"))
            if datetime.now(expires_at.tzinfo) > expires_at:
                raise HTTPException(status_code=400, detail="Verification code has expired. Please register again.")

            # 3. Mark OTP as used
            db.table("email_verifications").update({"is_used": True}).eq("id", res.data[0]["id"]).execute()

            # 4. Mark user as verified
            db.table("users").update({"is_email_verified": True}).eq("email", str(request.email)).execute()

            return {"status": "success", "message": "Email verified successfully. You can now login."}
        except Exception as e:
            logger.error(f"VERIFY ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=500, detail=f"Server error during verification: {str(e)}")

    @staticmethod
    def login(db, user: UserLogin):
        try:
            db_role = "educator" if user.role == "teacher" else user.role
            # 1. Fetch user by email and role
            response = db.table("users").select("*").eq("email", str(user.email)).eq("role", db_role).execute()
            
            if not response.data:
                raise HTTPException(status_code=401, detail=f"Invalid email, password, or role for {user.role}")

            db_user = response.data[0]

            # 2. Check if verified
            if not db_user.get("is_email_verified"):
                raise HTTPException(status_code=403, detail="Email not verified. Please complete registration.")

            # 2.5 Check if approved
            if db_user.get("approval_status") != "approved":
                raise HTTPException(status_code=403, detail="Account is pending admin approval.")

            # 3. Verify hashed password
            if not verify_password(user.password, db_user["password_hash"]):
                raise HTTPException(status_code=401, detail="Invalid email or password")
            
            # 4. Cleanup and return
            db_user.pop("password_hash", None)
            if db_user.get("role") == "educator":
                db_user["role"] = "teacher"
                
            # 5. Generate secure JWT token encapsulating the user identity
            access_token = create_access_token(
                subject=db_user["email"], 
                extra_claims={"id": db_user["id"], "role": db_user["role"]}
            )
            
            return {
                "status": "success", 
                "user": db_user,
                "access_token": access_token,
                "token_type": "bearer"
            }
        except Exception as e:
            logger.error(f"LOGIN ERROR: {str(e)}")
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=400, detail=str(e))

    @staticmethod
    def forgot_password(db, request: ForgotPasswordRequest):
        try:
            user_query = db.table("users").select("*").eq("email", str(request.email)).execute()
            if not user_query.data:
                raise HTTPException(status_code=404, detail="Email not found")

            # 3. Manage OTP and Rate Limit (increments attempts in same row if same day)
            otp = AuthService._manage_otp_and_limit(db, request.email, "password_reset", user_query.data[0]["id"])

            success = send_otp_email(str(request.email), otp, purpose="reset")
            
            if success:
                return {"status": "success", "message": "Reset code sent to email"}
            else:
                return {"status": "partial_success", "message": "Reset code generated but email failed"}
        except Exception as e:
            logger.error(f"FORGOT_PASSWORD ERROR: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e))

    @staticmethod
    def verify_otp(db, request: VerifyOTPRequest):
        try:
            # Verify for forgot_password purpose
            res = db.table("email_verifications")\
                    .select("*")\
                    .eq("email", str(request.email))\
                    .eq("otp", str(request.otp))\
                    .eq("is_used", False)\
                    .eq("purpose", "password_reset")\
                    .order("created_at", desc=True)\
                    .limit(1)\
                    .execute()

            if not res.data:
                raise HTTPException(status_code=400, detail="Invalid verification code")

            expires_at = datetime.fromisoformat(res.data[0]["expires_at"].replace("Z", "+00:00"))
            if datetime.now(expires_at.tzinfo) > expires_at:
                raise HTTPException(status_code=400, detail="Verification code has expired")

            # Mark as used
            db.table("email_verifications").update({"is_used": True}).eq("id", res.data[0]["id"]).execute()

            return {"status": "success", "message": "OTP verified"}
        except Exception as e:
            logger.error(f"VERIFY_OTP ERROR: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e))

    @staticmethod
    def get_active_categories(db):
        try:
            res = db.table("categories").select("id, name").eq("is_active", True).execute()
            return res.data
        except Exception as e:
            logger.error(f"GET_ACTIVE_CATEGORIES ERROR: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to fetch categories: {str(e)}")

    @staticmethod
    def reset_password(db, request: ResetPasswordRequest):
        try:
            hashed_password = get_password_hash(request.new_password)
            response = db.table("users").update({"password_hash": hashed_password}).eq("email", str(request.email)).execute()
            
            if response.data:
                return {"status": "success", "message": "Password updated successfully"}
            else:
                raise HTTPException(status_code=400, detail="Could not update password")
        except Exception as e:
            logger.error(f"RESET_PASSWORD ERROR: {str(e)}")
            raise HTTPException(status_code=400, detail=str(e))
