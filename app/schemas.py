from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime
from typing import Optional


class RegisterRequest(BaseModel):
    username: str
    email: EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def username_not_empty(cls, v):
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Имя пользователя должно быть минимум 3 символа")
        if len(v) > 50:
            raise ValueError("Имя пользователя слишком длинное")
        if not v.replace("_", "").isalnum():
            raise ValueError("Только буквы, цифры и подчёркивание")
        return v

    @field_validator("password")
    @classmethod
    def password_valid(cls, v):
        if len(v) < 6:
            raise ValueError("Пароль должен быть минимум 6 символов")
        if v.strip() == "":
            raise ValueError("Пароль не может быть пустым")
        return v


class LoginRequest(BaseModel):
    username: str
    password: str

    @field_validator("username", "password")
    @classmethod
    def not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("Поле не может быть пустым")
        return v


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    created_at: datetime

    class Config:
        from_attributes = True


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    schema_sql: str
    difficulty: str

    class Config:
        from_attributes = True


class SubmitRequest(BaseModel):
    query: str

    @field_validator("query")
    @classmethod
    def query_not_empty(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("SQL-запрос не может быть пустым")
        if len(v) > 2000:
            raise ValueError("Слишком длинный запрос (максимум 2000 символов)")
        return v


class SubmitResponse(BaseModel):
    is_correct: bool
    feedback: str
    user_result: Optional[list] = None
    expected_result: Optional[list] = None


