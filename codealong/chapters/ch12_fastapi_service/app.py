# -*- coding: utf-8 -*-
"""第 12 章：FastAPI 应用入口。"""

from __future__ import annotations

try:
    from fastapi import FastAPI
except Exception:  # pragma: no cover
    FastAPI = None

from qa_core.api.chat import router as chat_router
from qa_core.api.error_handlers import register_api_exception_handlers


def create_app():
    if FastAPI is None:
        return None
    app = FastAPI(title="KnowForge Codealong API")
    register_api_exception_handlers(app)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    if chat_router is not None:
        app.include_router(chat_router)
    return app


app = create_app()

