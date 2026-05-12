from typing import Generator
from app.db.database import supabase
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from app.core.security import SECRET_KEY, ALGORITHM

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/login")

def get_db():
    try:
        yield supabase
    finally:
        pass

def get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials or user does not exist",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: int = payload.get("id")
        role: str = payload.get("role")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    # Verify user actually exists in the database
    user_res = db.table("users").select("id").eq("id", user_id).execute()
    if not user_res.data:
        raise credentials_exception
        
    return {"id": user_id, "role": role}

def get_admin_user(current_user: dict = Depends(get_current_user)):
    role = current_user.get("role")
    if not role or str(role).lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Not enough privileges to perform this action. Detected role: {role}"
        )
    return current_user

def get_teacher_user(current_user: dict = Depends(get_current_user)):
    role = current_user.get("role")
    if not role or str(role).lower() not in ["teacher", "educator"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Not enough privileges to perform this action. Detected role: {role}"
        )
    return current_user
