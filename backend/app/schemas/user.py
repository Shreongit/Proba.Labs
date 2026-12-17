from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field, field_validator, model_validator

from app.schemas.common import BaseSchema


class UserCreate(BaseSchema):
    """Schema for user registration."""

    email: EmailStr
    password: str = Field(min_length=12, max_length=72)
    full_name: str = Field(min_length=2, max_length=100)

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, password: str) -> str:
        if len(password.encode("utf-8")) > 72:
            raise ValueError("Password cannot exceed 72 UTF-8 bytes.")
        return password


class UserResponse(BaseSchema):
    """Public user information."""

    id: UUID
    email: EmailStr
    full_name: str
    is_active: bool
    is_verified: bool
    created_at: datetime


class UserUpdate(BaseSchema):
    """Schema for updating user profile information."""

    email: EmailStr | None = None
    full_name: str | None = Field(default=None, min_length=2, max_length=100)

    @model_validator(mode="after")
    def require_profile_field(self) -> "UserUpdate":
        if self.email is None and self.full_name is None:
            raise ValueError("At least one profile field must be provided.")
        return self