from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SensorMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    sensor_id: str = Field(
        min_length=1,
        max_length=32,
        pattern=r"^[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?$",
    )
    quantity: Literal["pressure", "flow", "level"]
    value: float | None
    unit: str = Field(min_length=1, max_length=8)
    quality: Literal["good", "uncertain", "invalid"]
    sequence: int = Field(ge=0)
    session: UUID
    measurement_date: datetime

    @field_validator("measurement_date")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("measurement_date must include a timezone")
        return value

    @model_validator(mode="after")
    def check_rules(self) -> "SensorMessage":
        allowed_units = {
            "pressure": {"bar", "mbar"},
            "flow": {"m3/h", "L/s"},
            "level": {"m", "cm"},
        }
        if self.unit not in allowed_units[self.quantity]:
            raise ValueError("unit is incompatible with quantity")
        if (self.value is None) != (self.quality == "invalid"):
            raise ValueError("value must be null if and only if quality is invalid")
        return self
