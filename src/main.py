"""Kova Kova Waffle uygulamasının giriş noktası."""

import logging
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.api import errors, routes
from src.db import get_engine, ping

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("waffle")

app = FastAPI(title="Kova Kova Waffle")
errors.register(app)
app.include_router(routes.router)


@app.get("/health")
def health(engine: Annotated[Engine, Depends(get_engine)]) -> JSONResponse:
    try:
        ping(engine)
    except SQLAlchemyError:
        logger.exception("Sağlık kontrolü: veritabanına ulaşılamadı")
        return JSONResponse({"status": "error", "database": "unreachable"}, 503)
    return JSONResponse({"status": "ok", "database": "ok"})


# Diğer bütün adresleri yakaladığı için en sonda kalmalı.
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True))
