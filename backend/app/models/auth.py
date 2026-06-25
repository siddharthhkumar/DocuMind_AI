"""Pydantic schemas for authentication and user validation."""

from datetime import datetime
import uuid
from pydantic import BaseModel, ConfigDict, Field


class UserBase(BaseModel):
    """Base fields shared by all user schemas."""
    email: str = Field(..., description="Unique email address of the user")
    full_name: str | None = Field(default=None, max_length=100, description="Full name of the user")


class UserCreate(UserBase):
    """Validation schema for user registration."""
    password: str = Field(..., min_length=8, max_length=100, description="Plain text password")


class UserLogin(BaseModel):
    """Validation schema for user authentication."""
    email: str = Field(..., description="Email address")
    password: str = Field(..., description="Password")


class UserUpdate(BaseModel):
    """Validation schema for updating user details."""
    email: str | None = Field(default=None, description="New email address")
    password: str | None = Field(default=None, min_length=8, max_length=100, description="New password")
    full_name: str | None = Field(default=None, max_length=100, description="New full name")


class UserResponse(UserBase):
    """Schema representing user data returned to the client."""
    id: uuid.UUID
    is_active: bool
    is_superuser: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    """Schema representing a JWT token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Schema representing the decoded JWT payload data."""
    user_id: str | None = None


class RefreshTokenRequest(BaseModel):
    """Schema representing a refresh token request."""
    refresh_token: str = Field(..., description="The refresh token value")
