import logging
import os
from contextlib import asynccontextmanager
from json import dumps
from typing import Any

from dotenv import load_dotenv
from fastapi import Body, FastAPI, Header, HTTPException
from fastapi.responses import Response
from pydantic import EmailStr, TypeAdapter, ValidationError
from supabase import create_client
from supabase_auth.errors import AuthApiError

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


@app.post("/auth/signup", status_code=201)
async def sign_up(email: str = Body(...), password: str = Body(...)):
    if not email or not email.strip():
        raise HTTPException(status_code=400, detail="Bad Request - Email is required")

    try:
        email_adapter.validate_python(email)
    except ValidationError:
        raise HTTPException(status_code=400, detail="Bad Request - Invalid email")

    if not password or not password.strip():
        raise HTTPException(status_code=400, detail="Bad Request - Password is required")

    try:
        response = supa.auth.sign_up({"email": email, "password": password})
    except AuthApiError as exc:
        raise HTTPException(status_code=400, detail=exc.message)
    return response.user


@app.post("/auth/login")
async def sign_in(email: str = Body(...), password: str = Body(...)):
    if not email or not email.strip():
        raise HTTPException(status_code=400, detail="Bad Request - Email is required")

    try:
        email_adapter.validate_python(email)
    except ValidationError:
        raise HTTPException(status_code=400, detail="Bad Request - Invalid email")

    if not password or not password.strip():
        raise HTTPException(status_code=400, detail="Bad Request - Password is required")

    try:
        response = supa.auth.sign_in_with_password({"email": email, "password": password})
    except AuthApiError as exc:
        raise HTTPException(status_code=401, detail=exc.message)

    return {
        "access_token": response.session.access_token,
        "refresh_token": response.session.refresh_token,
    }


@app.get("/public/info")
async def public_info():
    return {"message": "Welcome stranger! This info is public."}


@app.get("/protected/profile")
async def protected_profile(authorization: str | None = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Access token required")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Access token required")

    try:
        response = supa.auth.get_user(token)
    except AuthApiError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return {
        "user_id": response.user.id,
        "email": response.user.email,
        "created_at": response.user.created_at,
    }
