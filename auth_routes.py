from fastapi import APIRouter, Depends, HTTPException, status, Response, Request
from pydantic import BaseModel, EmailStr
from typing import Optional, Union

from database import get_db
from db_models import User
from services.auth_service import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

class UserRegisterSchema(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str

class UpdateProfileSchema(BaseModel):
    full_name: str

class UserResponseSchema(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    is_active: bool = True

    class Config:
        from_attributes = True

class TokenResponseSchema(BaseModel):
    access_token: str
    token_type: str
    user: UserResponseSchema

@router.post("/register", response_model=TokenResponseSchema, status_code=201)
def register_user(user_data: UserRegisterSchema, response: Response, db = Depends(get_db)):
    """Registers a new user in MongoDB and sets authentication cookie."""
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection error.")

    clean_email = str(user_data.email).strip().lower()
    existing_doc = db.users.find_one({"email": clean_email})
    if existing_doc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email address is already registered"
        )
    
    hashed_pwd = hash_password(user_data.password)
    new_user = User(
        email=clean_email,
        full_name=user_data.full_name,
        hashed_password=hashed_pwd
    )
    user_dict = new_user.to_dict()
    db.users.insert_one(user_dict)

    # Set auth cookie for instant login on registration
    access_token = create_access_token(data={"sub": new_user.email})
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=86400, # 24 hours
        samesite="lax"
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": new_user
    }

@router.post("/login", response_model=TokenResponseSchema)
def login_user(login_data: UserLoginSchema, response: Response, db = Depends(get_db)):
    """Authenticates user via JSON payload and sets persistent HTTP-only cookie using MongoDB."""
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection error.")

    clean_email = str(login_data.email).strip().lower()
    user_doc = db.users.find_one({"email": clean_email})
    user = User.from_dict(user_doc) if user_doc else None

    if not user or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": user.email})

    # Set persistent cookie so page refresh keeps user logged in
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=86400, # 24 hours
        samesite="lax"
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }

@router.post("/logout")
def logout_user(response: Response):
    """Clears the authentication cookie."""
    response.delete_cookie("access_token")
    return {"message": "Successfully logged out"}

@router.get("/me", response_model=UserResponseSchema)
def read_current_user(current_user: User = Depends(get_current_user)):
    """Returns details of the currently logged-in user from Cookie or Authorization header."""
    return current_user

@router.put("/profile", response_model=UserResponseSchema)
def update_profile(
    profile_data: UpdateProfileSchema,
    current_user: User = Depends(get_current_user),
    db = Depends(get_db)
):
    """Updates the full name of the currently authenticated user in MongoDB."""
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection error.")

    current_user.full_name = profile_data.full_name
    db.users.update_one(
        {"email": current_user.email},
        {"$set": {"full_name": profile_data.full_name}}
    )
    return current_user
