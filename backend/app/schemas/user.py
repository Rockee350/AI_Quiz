from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from uuid import UUID


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: UUID
    name: str
    email: str
    join_date: datetime
    elo_rating: int
    is_active: bool
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class UserProfile(BaseModel):
    id: UUID
    name: str
    email: str
    join_date: datetime
    elo_rating: int
    total_quizzes: int
    total_questions_answered: int
    average_score: float
    badges_count: int
    
    class Config:
        from_attributes = True
