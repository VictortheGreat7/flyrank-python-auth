import logging
import os
from contextlib import asynccontextmanager
from json import dumps
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import Response
from supabase import create_client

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


app = FastAPI(default_response_class=PrettyJSONResponse, lifespan=lifespan)


def init_supabase():
    url: str = os.environ.get("SUPABASE_URL")
    key: str = os.environ.get("SUPABASE_KEY")
    return create_client(url, key)
