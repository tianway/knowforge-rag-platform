# Changelog

本文件记录仓库阶段版本，不属于学生讲义正文。

## v1.1.0-codealong-complete

发布日期：2026-06-12

### 阶段定位

稳定 `pytest tests -q` 的本机导入路径，巩固企业级 RAG 项目的核心链路工程闭环。

### 新增内容

- 新增 `pytest.ini`，保证本机直接运行 `pytest tests -q` 时能稳定导入 `qa_core`

### 验证结果

- `pytest tests -q` 通过：72 passed，13 subtests passed
- `python scripts\check_project_guardrails.py` 通过
- `python scripts\check_no_polyfill_io.py` 通过
- `docker compose --env-file .env.compose config --quiet` 通过
- `python -m compileall -q qa_core scripts app.py` 通过

### 维护说明

该标签保留为工程闭环阶段节点。后续一期修复走 `phase1-maintenance`，二期能力走 `phase2-graphrag`。

## v1.0.0-phase1-baseline

发布日期：2026-06-12

### 阶段定位

一期完整项目基线。包含多场景企业级 RAG 项目的主项目代码、讲义、动画、测试和 Docker 部署结构。

### 核心能力

- 多场景 RAG 问答
- FAQ 直出与文档 RAG 链路
- Milvus dense + sparse 混合检索
- source 推断与数据隔离
- 知识库版本管理
- 入库与质量检查
- 回归测试与评测脚本
- FastAPI 服务与前端页面
- Docker Compose 部署

### 维护说明

该标签保留为一期项目基线。后续一期修复走 `phase1-maintenance`，二期能力走 `phase2-graphrag`。
