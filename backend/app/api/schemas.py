from typing import Literal

from pydantic import BaseModel, Field


class ProfileInput(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    access_code: str = Field(default="", max_length=256)


class ConfirmInput(BaseModel):
    batch_id: str = Field(min_length=1, max_length=64)
    answer: Literal["yes", "no"]
