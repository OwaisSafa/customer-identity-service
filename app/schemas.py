"""Pydantic request/response schemas for /identify."""

import phonenumbers
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class IdentifyRequest(BaseModel):
    email: EmailStr | None = None
    phoneNumber: str | None = Field(default=None, examples=["+919812345678"])

    @field_validator("phoneNumber")
    @classmethod
    def validate_phone(cls, v: str | None) -> str | None:
        if v is None:
            return None
        try:
            # Parse without default region to strictly require a country code (e.g., +91)
            parsed = phonenumbers.parse(v, None)
            
            # Format to E.164 (+916363341441) and strip the '+' to store cleanly in DB
            formatted = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
            return formatted.replace("+", "")
        except phonenumbers.NumberParseException:
            raise ValueError("Invalid phone number format. A country code (e.g., +91) is required.")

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
