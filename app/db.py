import os
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)


class Base(DeclarativeBase):
    pass


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str]
    battery_id: Mapped[str]
    soh_percent: Mapped[float]


def get_session():
    with Session(engine, expire_on_commit=False) as session:
        yield session


def save(session, user, battery_id, soh_percent):
    row = Prediction(owner=user, battery_id=battery_id, soh_percent=soh_percent)
    session.add(row)
    session.commit()
    return row


def history(session, user, battery_id, limit, offset):
    query = select(Prediction).where(Prediction.owner == user)
    if battery_id is not None:
        query = query.where(Prediction.battery_id == battery_id)
    return session.scalars(query.order_by(Prediction.id).limit(limit).offset(offset)).all()


def by_id(session, prediction_id):
    return session.get(Prediction, prediction_id)


def remove(session, row):
    session.delete(row)
    session.commit()
