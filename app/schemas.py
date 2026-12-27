import json
from pathlib import Path
from typing import Annotated, Literal, Self
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

EXAMPLE = json.loads((Path(__file__).resolve().parents[1] / "examples/cycle.json").read_text())
BatteryId = Annotated[str, Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")]
Seconds = Annotated[float, Field(strict=True, ge=0, le=7200)]
Volts = Annotated[float, Field(strict=True, ge=1.5, le=4.3)]


class Info(BaseModel):
    description: str
    model: str
    nominal_capacity_ah: float
    discharge_current_a: float


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=64, examples=["demo"])
    password: SecretStr = Field(min_length=1, max_length=256)


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class Discharge(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [EXAMPLE]})
    battery_id: BatteryId
    current_a: Literal[2] = Field(description="Модуль постоянного тока разряда, А")
    time_s: list[Seconds] = Field(min_length=5, max_length=10000, description="Время от начала, с")
    voltage_v: list[Volts] = Field(min_length=5, max_length=10000, description="Напряжение, В")

    @model_validator(mode="after")
    def check_curve(self) -> Self:
        t, v = self.time_s, self.voltage_v
        if len(t) != len(v):
            raise ValueError("Каждому моменту времени должно соответствовать напряжение")
        if t[0] != 0 or any(a >= b for a, b in zip(t, t[1:])):
            raise ValueError("Время должно начинаться с 0 и строго возрастать")
        if v[0] < 3.9 or min(v) > 3.2:
            raise ValueError("Нужен разряд с напряжения от 3.9 В до 3.2 В или ниже")
        return self


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    battery_id: BatteryId
    soh_percent: float = Field(ge=0, le=100, description="Оценка SOH в процентах от 2 А·ч")
