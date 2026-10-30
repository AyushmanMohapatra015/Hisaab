from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.nlu.parse import validate_keypad_rupees


class ProfileInput(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    access_code: str = Field(default="", max_length=256)


class ConfirmInput(BaseModel):
    batch_id: str = Field(min_length=1, max_length=64)
    answer: Literal["yes", "no"]


class KeypadClarificationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    revision: str = Field(min_length=1, max_length=64)
    field: Literal["rate", "amount"]
    value: str = Field(min_length=1, max_length=9)

    @field_validator("revision")
    @classmethod
    def _validate_revision(cls, value: str) -> str:
        if not value.isascii() or any(ch not in "0123456789abcdef" for ch in value):
            raise ValueError("invalid_revision")
        return value

    @field_validator("value")
    @classmethod
    def _validate_value(cls, value: str) -> str:
        validate_keypad_rupees(value)
        return value
