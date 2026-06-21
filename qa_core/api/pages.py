"""页面、健康检查和会话创建路由。不参与 RAG 检索和答案生成。"""

from __future__ import annotations

import uuid

from fastapi import APIRouter
from fastapi.responses import FileResponse

from qa_core.scenarios.registry import resolve_scenario


router = APIRouter()


def _static_page(path: str):
    """返回一个禁止浏览器缓存的静态文件响应。"""
    return FileResponse(path, headers={"Cache-Control": "no-store"})


@router.get("/")
async def read_root():
    """提供单页聊天界面，并禁止浏览器缓存旧版 JS。"""
    return _static_page("static/index.html")


@router.get("/admin")
async def read_admin_page():
    """提供本地管理诊断状态页。"""
    return _static_page("static/admin.html")


@router.get("/health")
async def health_check():
    """容器与本地健康检查接口。"""
    scenario = resolve_scenario()
    return {
        "status": "healthy",
        "engine": "langchain_milvus_hybrid",
        "active_scenario_id": scenario.scenario_id,
        "active_scenario_name": scenario.display_name,
    }


@router.post("/api/create_session")
async def create_session(scenario_id: str | None = None):
    """创建页面端使用的会话 ID。"""
    scenario = resolve_scenario(scenario_id)
    return {"session_id": f"{scenario.scenario_id}:{uuid.uuid4()}", "scenario_id": scenario.scenario_id}
