# -*- coding: utf-8 -*-
"""第 17 章：带入库质量评估能力的 API 应用入口。"""

from __future__ import annotations

try:
    from fastapi import FastAPI
except Exception:  # pragma: no cover
    FastAPI = None

from qa_core.api.chat import router as chat_router
from qa_core.api.error_handlers import register_api_exception_handlers
from qa_core.api.kb_versions import router as kb_versions_router
from qa_core.config.logging_config import get_logger
from qa_core.config.preflight import validate_runtime_environment
from qa_core.config.settings import get_settings

logger = get_logger(__name__)


def create_app(*, run_preflight: bool = True):
    if FastAPI is None:
        return None
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    register_api_exception_handlers(app)
    if run_preflight:
        summary = validate_runtime_environment(settings)
        app.state.preflight_summary = summary
        logger.info("Runtime preflight passed: %s", summary)

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {"status": "ok", "preflight": getattr(app.state, "preflight_summary", None)}

    if chat_router is not None:
        app.include_router(chat_router)
    if kb_versions_router is not None:
        app.include_router(kb_versions_router)
    return app


app = create_app()
