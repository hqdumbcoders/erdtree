import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

MAX_INT = 2_147_483_647


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    label: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    duration: int = Field(gt=0, le=MAX_INT)
    price: int = Field(ge=0, le=MAX_INT)


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    label: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    duration: int | None = Field(default=None, gt=0, le=MAX_INT)
    price: int | None = Field(default=None, ge=0, le=MAX_INT)

    @model_validator(mode="after")
    def validate_update(self) -> ProductUpdate:
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")

        for field in ("label", "duration", "price"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")

        return self


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    external_id: uuid.UUID
    master_id: uuid.UUID
    label: str
    description: str | None
    duration: int
    price: int
    currency: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
