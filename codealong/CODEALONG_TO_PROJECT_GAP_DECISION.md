# Codealong 与完整项目差异决策

## 决策

跟敲项目不保留“教学替身”差异。凡是完整项目 RAG 主链路需要的模块，都按章节增量引入真实实现；到第 19 章时，`qa_core` 主链路文件必须与完整项目收束。

## 差异清单

| 文件 | 决策 | 说明 |
| --- | --- | --- |
| `qa_core/*` | `mainline` | 第 19 章已经补齐完整项目 `qa_core` 主链路文件，后续只允许同步真实实现，不允许保留替身。 |
| `app.py` | `mainline` | Web 入口跟随完整项目启动、preflight、API 与静态讲义配置。 |
| `docs/appendix/*` | `appendix` | 附录可以扩展讲解背景知识，但不能改变章节主线代码。 |
| `site/*`、`static/*` | `productization` | 课程站点和静态资源属于展示/发布增强，不作为 RAG 主链路替代实现。 |

## 主线补齐顺序

1. 第 05-07 章只完成入口路由、检索计划、真实 LLM 改写与查询变体，不伪造 FAQ 标准答案。
2. 第 08 章接入真实 `MilvusHybridStore`，FAQ/doc 检索不使用内存替身。
3. 第 09-12 章补齐 QAService、历史、Pipeline 和 API，所有服务入口复用真实主链路。
4. 第 13-16 章补齐 preflight、知识库版本、DataScope 和真实入库写入。
5. 第 17-19 章补齐质量验收、测试门禁和 LangSmith adapter；环境缺失时失败或明确显示未启用，不写本地替代 trace。

## 不允许的差异

- 内存替代 Milvus；
- 本地假 LLM；
- 内存历史替代 MySQL；
- 本地 trace 缓冲替代 LangSmith；
- 测试 mock 掉核心业务依赖；
- 配置字典模拟 FAQ 标准答案。
