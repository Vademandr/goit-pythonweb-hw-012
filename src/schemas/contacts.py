import re
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


class ContactBase(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    birthday: date
    additional_data: str | None = None

    @field_validator("first_name", "last_name")
    @classmethod
    def name_length(cls, v: str) -> str:
        if not 1 <= len(v.strip()) <= 50:
            raise ValueError("must be between 1 and 50 characters")
        return v.strip()

    @field_validator("phone")
    @classmethod
    def phone_format(cls, v: str) -> str:
        if not re.fullmatch(r"[\d\s\+\-\(\)]{7,20}", v):
            raise ValueError("invalid phone number format")
        return v


class ContactCreate(ContactBase):
    pass


class ContactUpdate(ContactBase):
    pass


class ContactResponse(ContactBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
