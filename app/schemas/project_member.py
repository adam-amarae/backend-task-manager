from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, field_validator


ProjectRole = Literal["owner", "admin", "member"]
AssignableProjectRole = Literal["admin", "member"]


class ProjectMemberAdd(BaseModel):
    email: EmailStr
    role: AssignableProjectRole = "member"

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class ProjectMemberRoleUpdate(BaseModel):
    role: AssignableProjectRole


class ProjectMemberResponse(BaseModel):
    user_id: UUID
    email: EmailStr
    full_name: str
    role: ProjectRole
    joined_at: datetime