from typing import Annotated
from fastapi import Depends, FastAPI, HTTPException, Path, Query
from sqlalchemy.orm import Session
from app import db
from app.auth import current_user, issue_token
from app.schemas import BatteryId, Discharge, Info, Login, PredictionOut, Token
from app.service import estimate

app = FastAPI(
    title="Battery SOH",
    version="1.0.0",
    description=(
        "Выполните POST /login и вставьте access_token в Authorize без префикса Bearer. "
        "POST /forward уже содержит пример разряда."
    ),
)
User = Annotated[str, Depends(current_user)]
DB = Annotated[Session, Depends(db.get_session)]


@app.get("/info", summary="Описание сервиса")
def info() -> Info:
    return Info(
        description="Оценка SOH Li-ion ячейки по одному разряду при 24 °C",
        model="MLP 4-8-1",
        nominal_capacity_ah=2,
        discharge_current_a=2,
    )

@app.post("/login", summary="Получить JWT на 30 минут")
def login(data: Login) -> Token:
    return issue_token(data)


@app.post("/forward", response_model=PredictionOut, summary="Оценить SOH и сохранить прогноз")
def forward(cycle: Discharge, user: User, session: DB):
    try:
        soh = estimate(cycle)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return db.save(session, user, cycle.battery_id, soh)


@app.get(
    "/history", response_model=list[PredictionOut], summary="Прогнозы в порядке возрастания id"
)
def history(
    user: User,
    session: DB,
    battery_id: BatteryId | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0, le=2**31 - 1),
):
    return db.history(session, user, battery_id, limit, offset)


@app.delete("/history/{id}", status_code=204, summary="Удалить свой прогноз")
def delete(id: Annotated[int, Path(ge=1, le=2**31 - 1)], user: User, session: DB):
    row = db.by_id(session, id)
    if row is None:
        raise HTTPException(404, "Прогноз не найден")
    if row.owner != user:
        raise HTTPException(403, "Чужой прогноз")
    db.remove(session, row)
