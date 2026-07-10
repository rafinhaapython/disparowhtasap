from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


# --- LOGIN / CADASTRO ---
class RequestOTP(BaseModel):
    identifier: str


class VerifyOTP(BaseModel):
    identifier: str
    code: str


class AdminLogin(BaseModel):
    email: EmailStr
    password: str


# --- TOKEN ---
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- USUARIO ---
class UserResponse(BaseModel):
    id: int
    email: Optional[str] = None
    phone: Optional[str] = None
    credits: int
    is_admin: bool

    class Config:
        from_attributes = True


# --- CONTATOS ---
class ContactCreate(BaseModel):
    name: str
    phone: str


class ContactResponse(BaseModel):
    id: int
    name: str
    phone: str
    created_at: datetime

    class Config:
        from_attributes = True


# --- ADMIN ---
class AddCreditsRequest(BaseModel):
    user_id: int
    amount: int


class AdminUserView(BaseModel):
    id: int
    email: Optional[str] = None
    phone: Optional[str] = None
    credits: int
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True