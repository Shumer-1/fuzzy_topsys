"""FastAPI application entry point."""

import logging
import os

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware

from app.application.event_bus import log_recommendation_event
from app.domain.events import RecommendationCalculated

from app.infrastructure.database import (
    Base,
    SessionLocal,
    engine
)

from app.infrastructure.seed import seed_database

from app.web.auth import RoleRequiredMiddleware
from app.web.routes import event_bus, router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)


event_bus.subscribe(
    RecommendationCalculated,
    log_recommendation_event
)


@asynccontextmanager
async def lifespan(_: FastAPI):

    # Создание таблиц PostgreSQL.
    Base.metadata.create_all(bind=engine)

    # Первоначальная загрузка профессий.
    with SessionLocal() as session:

        inserted = seed_database(session)

        if inserted:
            logging.getLogger(__name__).info(
                "Загружено демонстрационных профессий: %s",
                inserted
            )

    yield


app = FastAPI(

    title="Профориентатор — Fuzzy TOPSIS",

    description=(
        "Сервис выбора профессии "
        "с ролями пользователя и администратора."
    ),

    version="1.2.0",

    lifespan=lifespan,

    # Порядок важен!
    # SessionMiddleware должен выполняться раньше
    # RoleRequiredMiddleware.

    middleware=[
        Middleware(
            SessionMiddleware,
            secret_key=os.getenv(
                "SESSION_SECRET_KEY",
                "dev-only-change-this-session-secret"
            ),
            session_cookie="career_choice_session",
            max_age=60 * 60 * 12,
            same_site="lax",
            https_only=(
                os.getenv(
                    "SESSION_HTTPS_ONLY",
                    "false"
                ).lower() == "true"
            ),
        ),

        Middleware(
            RoleRequiredMiddleware
        ),
    ],
)


# Подключение статических файлов.
app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)


# Подключение маршрутов.
app.include_router(router)


@app.get("/health")
def health():

    return {
        "status": "ok"
    }