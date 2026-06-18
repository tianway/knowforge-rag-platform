# 第 11 章：Prompt 工程与 Profile

## 本章目标

根据问题意图和风险类别选择 Prompt Profile，并把历史、资料上下文和问题组合成最终回答提示词。

## 和上一章的关系

第 10 章已经完成 RAG Pipeline 主流程，但生成阶段还是确定性拼装。本章补上 `qa_core/prompts` 三件套，并让 `rag.stream_query()` 在生成阶段选择 profile、构造 user prompt、记录 prompt 诊断信息。

## 本章代码

- `codealong/chapters/ch11_prompt_engineering/qa_core/prompts/profiles.py`
- `codealong/chapters/ch11_prompt_engineering/qa_core/prompts/selector.py`
- `codealong/chapters/ch11_prompt_engineering/qa_core/prompts/templates.py`
- `codealong/chapters/ch11_prompt_engineering/qa_core/pipeline/context.py`
- `codealong/chapters/ch11_prompt_engineering/qa_core/pipeline/rag.py`
- `codealong/chapters/ch11_prompt_engineering/scripts/demo_prompt_profile.py`

## 运行

```powershell
cd D:\workspace\knowforge-rag-platform\codealong\chapters\ch11_prompt_engineering
python scripts\demo_prompt_profile.py "报销超过5000需要谁审批" --intent FAQ_QUERY --debug
python scripts\demo_prompt_profile.py "公司入职流程文档在哪里查看" --source hr
```

## 测试

```powershell
python -m unittest discover -s tests
```

## 对应主项目源码

- `qa_core/prompts/profiles.py`
- `qa_core/prompts/selector.py`
- `qa_core/prompts/templates.py`

## 本章边界

本章只构造 Prompt Profile 和 user prompt，并在课堂版回答里展示所选 profile；真实外部 LLM 流式调用和引用补强仍保留到后续章节。
