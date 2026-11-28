import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from config import settings

router = APIRouter()


class LoginBody(BaseModel):
    password: str


def require_admin(authorization: str | None = Header(default=None)) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Admin token is required.")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Admin token is invalid.") from exc


@router.post("/login")
def login(body: LoginBody):
    if not settings.admin_password or not settings.jwt_secret:
        raise HTTPException(status_code=500, detail="Admin login is not configured.")
    if not secrets.compare_digest(body.password, settings.admin_password):
        raise HTTPException(status_code=401, detail="Incorrect password.")
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    token = jwt.encode({"role": "admin", "exp": expires}, settings.jwt_secret, algorithm="HS256")
    return {"token": token}
