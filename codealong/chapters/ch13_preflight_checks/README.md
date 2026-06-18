# 第 13 章：启动前置校验

## 本章目标

为第 12 章 FastAPI 应用入口补上 settings、统一日志和启动前置校验。

## 和上一章的关系

第 12 章已经有 API 入口，但启动时还不会检查关键配置。本章新增 `qa_core/config/settings.py`、`preflight.py`、`logging_config.py`，并让 `app.py` 在创建应用时执行 fail-fast 校验。

## 本章代码

- `codealong/chapters/ch13_preflight_checks/app.py`
- `codealong/chapters/ch13_preflight_checks/qa_core/config/settings.py`
- `codealong/chapters/ch13_preflight_checks/qa_core/config/preflight.py`
- `codealong/chapters/ch13_preflight_checks/qa_core/config/logging_config.py`
- `codealong/chapters/ch13_preflight_checks/scripts/demo_preflight.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch13_preflight_checks
python scripts\demo_preflight.py
uvicorn app:app --reload
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/config/preflight.py`
- `qa_core/config/settings.py`
- `qa_core/config/logging_config.py`
- `app.py`

## 本章边界

本章不提供本地替代依赖。preflight 会读取真实 settings、场景配置和关键路径，配置缺失、占位值或真实依赖不可用时应 fail-fast 暴露问题。

本章目录：`codealong/chapters/ch13_preflight_checks`
