import os
import re
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from . import store

router = APIRouter()
bearer = HTTPBearer(auto_error=False)


def guard(text: str):
    if re.search(r"(?i)\b(?:otp|pin|password|cvv|passcode)\b|ओटीपी|पासवर्ड|पिन\s*\d|(?:\d[ -]?){13,19}", text):
        raise HTTPException(422, "Remove credentials and card numbers. Use synthetic details only.")


def secret():
    value = os.getenv("JWT_SECRET", "")
    if len(value) < 32:
        raise RuntimeError("Run python setup_env.py to initialize JWT_SECRET")
    return value


def current(token: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if token:
        try:
            owner = jwt.decode(token.credentials, secret(), algorithms=["HS256"],
                               audience="saathi-demo", options={"require": ["exp", "sub"]})["sub"]
            if store.user_exists(owner):
                return owner
        except jwt.InvalidTokenError:
            pass
    raise HTTPException(401, "Invalid or expired demo session", headers={"WWW-Authenticate": "Bearer"})


Owner = Annotated[str, Depends(current)]


class Login(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_at: datetime
    user_id: str


class Profile(BaseModel):
    id: str
    name: str
    simulation: bool


@router.post("/auth/demo", response_model=Login)
def login():
    return issue(store.create_user())


def issue(owner):
    expiry = datetime.now(timezone.utc) + timedelta(hours=24)
    token = jwt.encode({"sub": owner, "exp": expiry, "aud": "saathi-demo"}, secret(), algorithm="HS256")
    refresh = jwt.encode({"sub": owner, "exp": datetime.now(timezone.utc)+timedelta(days=60),
                          "aud": "saathi-demo-renew"}, secret(), algorithm="HS256")
    return {"access_token": token, "refresh_token":refresh, "token_type": "bearer", "expires_at": expiry, "user_id": owner}


@router.get("/users/me", response_model=Profile)
def profile(owner: Owner):
    from .context_tools import applicant
    with store._transaction() as conn:
        return {"id": owner, "name": applicant(conn,owner)["name"], "simulation": True}


@router.post("/demo/reset")
def reset(owner: Owner) -> dict[str, bool]:
    store.reset(owner)
    return {"reset": True, "simulation": True}


@router.post("/auth/renew", response_model=Login)
def renew(token: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if token:
        try:
            data = jwt.decode(token.credentials, secret(), algorithms=["HS256"],
                              audience=["saathi-demo-renew", "saathi-demo"],
                              options={"require":["sub","exp","aud"]})
            if store.user_exists(data["sub"]):
                return issue(data["sub"])
        except jwt.InvalidTokenError:
            pass
    raise HTTPException(401, "Demo identity expired")
