import uuid

from pydantic import Field

from app.core.schema import CamelModel


class LoginRequest(CamelModel):
    email: str = Field(min_length=3, max_length=254, examples=["owner@demo-furniture.example"])
    password: str = Field(min_length=1, max_length=256)


class MembershipOut(CamelModel):
    organization_id: uuid.UUID
    organization_name: str
    organization_identifier: str
    role: str


class MeOut(CamelModel):
    id: uuid.UUID
    email: str
    full_name: str
    memberships: list[MembershipOut]
