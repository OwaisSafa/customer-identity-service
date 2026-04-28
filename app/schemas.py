"""Pydantic request/response schemas for /identify."""

from pydantic import BaseModel, EmailStr, Field, model_validator


class IdentifyRequest(BaseModel):
    email: EmailStr | None = None
    phoneNumber: str | None = Field(default=None, pattern=r"^\d+$", examples=["1234567890"])

    @model_validator(mode="after")
    def require_at_least_one(self) -> "IdentifyRequest":
        if not self.email and not self.phoneNumber:
            raise ValueError("At least one of email or phoneNumber must be provided")
        return self


class ContactPayload(BaseModel):
    primaryContactId: int
    emails: list[str]
    phoneNumbers: list[str]
    secondaryContactIds: list[int]


class IdentifyResponse(BaseModel):
    contact: ContactPayload
