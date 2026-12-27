import os
from datetime import UTC, datetime, timedelta
from secrets import compare_digest
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.schemas import Login, Token

SECRET = os.environ["JWT_SECRET"]
PASSWORD = os.environ["API_PASSWORD"]
USERNAME = "demo"
if len(SECRET.encode()) < 32 or not PASSWORD:
    raise RuntimeError("Не заданы JWT_SECRET или API_PASSWORD в .env")

bearer = HTTPBearer(auto_error=False, bearerFormat="JWT")


def unauthorized():
    return HTTPException(
        401, "Неверные данные входа или токен", headers={"WWW-Authenticate": "Bearer"}
    )


def issue_token(data: Login) -> Token:
    password = data.password.get_secret_value().encode()
    if data.username != USERNAME or not compare_digest(password, PASSWORD.encode()):
        raise unauthorized()
    expires = datetime.now(UTC) + timedelta(minutes=30)
    token = jwt.encode({"sub": USERNAME, "exp": expires}, SECRET, algorithm="HS256")
    return Token(access_token=token)


def current_user(auth: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if auth is None:
        raise unauthorized()
    try:
        payload = jwt.decode(
            auth.credentials, SECRET, algorithms=["HS256"], options={"require": ["sub", "exp"]}
        )
    except jwt.InvalidTokenError:
        raise unauthorized() from None
    if payload["sub"] != USERNAME:
        raise unauthorized()
    return payload["sub"]
