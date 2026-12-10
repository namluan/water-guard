"""Sensor message model (WG-14 contract, docs/spec-mqtt.md).

Values follow the README "Conventions de valeurs": the 11 sensors, mH2O / L/s / m,
GOOD / UNCERTAIN / BAD.
"""
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


SensorId = Literal[
    "PRES-01", "PRES-02", "PRES-03", "PRES-04", "PRES-05",
    "FLOW-01", "FLOW-02", "FLOW-03", "FLOW-04", "FLOW-05",
    "LEVEL-01",
]

UNIT_BY_QUANTITY = {"pressure": "mH2O", "flow": "L/s", "level": "m"}


class SensorMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"]
    sensor_id: SensorId
    quantity: Literal["pressure", "flow", "level"]
    value: float | None
    unit: Literal["mH2O", "L/s", "m"]
    quality: Literal["GOOD", "UNCERTAIN", "BAD"]
    sequence: int = Field(ge=0)
    session: UUID
    measurement_date: datetime

    @field_validator("measurement_date")
    @classmethod
    def require_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("measurement_date must include a timezone")
        if value.utcoffset().total_seconds() != 0:
            raise ValueError("measurement_date must be in UTC (Z)")
        return value

    @model_validator(mode="after")
    def check_rules(self) -> "SensorMessage":
        if self.unit != UNIT_BY_QUANTITY[self.quantity]:
            raise ValueError("unit is incompatible with quantity")
        if (self.value is None) != (self.quality == "BAD"):
            raise ValueError("value must be null if and only if quality is BAD")
        return self
