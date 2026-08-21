import logging
import os
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from json import dumps
from typing import Any

from dotenv import load_dotenv
from fastapi import Body, Depends, FastAPI, Header, HTTPException
from fastapi.responses import Response
from fastapi.security import HTTPBearer
from pydantic import EmailStr, TypeAdapter, ValidationError
from supabase import create_client
from supabase_auth.errors import (
    AuthApiError,
    AuthInvalidJwtError,
    AuthSessionMissingError,
)

load_dotenv()


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Server running and connected to Supabase")
    yield


class PrettyJSONResponse(Response):
    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        return (
            dumps(
                content,
                indent=2,
            )
            + "\n"
        ).encode("utf-8")


def init_supabase():
    url: str = os.environ.get("SUPABASE_URL")
    key: str = os.environ.get("SUPABASE_KEY")
    return create_client(url, key)


supa = init_supabase()
email_adapter = TypeAdapter(EmailStr)
app = FastAPI(default_response_class=PrettyJSONResponse, lifespan=lifespan)
security = HTTPBearer()


def get_current_user(authorization: str | None = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Access token required")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Access token required")

    try:
        claims = supa.auth.get_claims(token)
    except AuthApiError, AuthInvalidJwtError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return claims.get("claims")


def validate_creds(email: str = Body(None), password: str = Body(None)):
    if not email or not email.strip():
        raise HTTPException(status_code=400, detail="Email is required")

    try:
        email_adapter.validate_python(email)
    except ValidationError:
        raise HTTPException(status_code=400, detail="Invalid email")

    if not password or not password.strip():
        raise HTTPException(status_code=400, detail="Password is required")

    return {"email": email, "password": password}


@app.post("/auth/signup", status_code=201)
async def sign_up(creds: dict = Depends(validate_creds)):
    try:
        response = supa.auth.sign_up(
            {"email": creds["email"], "password": creds["password"]}
        )
    except AuthApiError as exc:
        raise HTTPException(status_code=400, detail=exc.message)
    return response.user


@app.post("/auth/login")
async def sign_in(creds: dict = Depends(validate_creds)):
    try:
        response = supa.auth.sign_in_with_password(
            {"email": creds["email"], "password": creds["password"]}
        )
    except AuthApiError as exc:
        raise HTTPException(status_code=401, detail=exc.message)

    return {
        "access_token": response.session.access_token,
        "refresh_token": response.session.refresh_token,
    }


@app.post("/auth/refresh")
async def refresh_token(refresh_token: str = Body(None)):
    try:
        new = supa.auth.refresh_session(refresh_token)
    except (AuthApiError, AuthSessionMissingError) as exc:
        raise HTTPException(status_code=401, detail=exc.message)

    return {
        "access_token": new.session.access_token,
        "refresh_token": new.session.refresh_token,
    }


@app.post(
    "/auth/logout",
    status_code=204,
    dependencies=[Depends(get_current_user), Depends(security)],
)
async def sign_out():
    try:
        supa.auth.sign_out()
    except AuthApiError as exc:
        raise HTTPException(status_code=401, detail=exc.message)


@app.get("/public/info")
async def public_info():
    return {"message": "Welcome stranger! This info is public."}


@app.get("/protected/profile", dependencies=[Depends(security)])
async def protected_profile(user=Depends(get_current_user)):
    return {
        "session_id": user.get("session_id"),
        "email": user.get("email"),
        "created_at": datetime.fromtimestamp(user.get("iat"), tz=UTC),
    }


@app.get("/protected/dashboard", dependencies=[Depends(security)])
async def protected_dashboard(user=Depends(get_current_user)):
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403, detail="I know you, but not everyone is allowed here"
        )

    return {
        "message": "Welcome to your Dashboard",
        "session_id": user.get("session_id"),
        "email": user.get("email"),
    }
